"""
WebSocket consumers for RFID integration.
"""

from channels.generic.websocket import AsyncJsonWebsocketConsumer
import logging

logger = logging.getLogger(__name__)


class RFIDReaderConsumer(AsyncJsonWebsocketConsumer):
    """
    WebSocket consumer for RFID readers.
    """

    async def connect(self):
        """
        Handle WebSocket connection.
        """
        self.reader_id = self.scope['url_route']['kwargs']['reader_id']
        logger.info(f"RFID reader {self.reader_id} connected")

        # Add to reader-specific group
        await self.channel_layer.group_add(
            f"rfid_reader_{self.reader_id}",
            self.channel_name
        )

        # Add to global asset updates group
        await self.channel_layer.group_add(
            "asset_updates",
            self.channel_name
        )

        await self.accept()

    async def disconnect(self, close_code):
        """
        Handle WebSocket disconnection.

        Args:
            close_code: The close code.
        """
        logger.info(f"RFID reader {self.reader_id} disconnected with code {close_code}")

        # Remove from reader-specific group
        await self.channel_layer.group_discard(
            f"rfid_reader_{self.reader_id}",
            self.channel_name
        )

        # Remove from global asset updates group
        await self.channel_layer.group_discard(
            "asset_updates",
            self.channel_name
        )

    async def receive_json(self, content):
        """
        Handle incoming WebSocket messages.

        Args:
            content: The message content.
        """
        logger.debug(f"Received message from RFID reader {self.reader_id}: {content}")

        # Process RFID scan data
        tag_id = content.get('tag_id')
        if tag_id:
            # Process tag scan
            await self.channel_layer.group_send(
                "asset_updates",
                {
                    "type": "asset.scanned",
                    "tag_id": tag_id,
                    "reader_id": self.reader_id,
                    "timestamp": content.get('timestamp')
                }
            )

    async def asset_scanned(self, event):
        """
        Handle asset scanned event.

        Args:
            event: The event data.
        """
        # Send message to WebSocket
        await self.send_json({
            "type": "asset_scanned",
            "tag_id": event["tag_id"],
            "reader_id": event["reader_id"],
            "timestamp": event["timestamp"]
        })
