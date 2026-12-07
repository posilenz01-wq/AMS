# US-RFID-MID-30: Event Type Classification

## User Story
As a system administrator, I want the RFID middleware to classify incoming events based on reader type and event type, so that events can be properly routed and processed according to their purpose.

## Acceptance Criteria
1. The middleware shall classify incoming RFID events into the following categories:
   - Movement events (from entry/exit readers)
   - Location verification events (from warehouse readers)
   - Handheld scan events (from handheld readers)
   - Unknown events (from unrecognized sources)
2. The classification shall be based on the reader_type and event_type fields in the incoming data
3. The middleware shall add a classification field to the normalized event data
4. The middleware shall route events to appropriate processing queues based on their classification
5. The middleware shall log the classification of each event for monitoring purposes
6. The middleware shall provide metrics on the volume of each event type

## Technical Notes
- This is a middleware-only feature that does not require Django changes
- Classification should happen early in the processing pipeline, after basic validation but before deduplication
- The classification should be extensible to accommodate new event types in the future
- Performance impact should be minimal as this is a lightweight operation

## Implementation Status
Implemented

## Implementation Details
The event type classification has been implemented in the RFID middleware with the following components:

1. **Data Models**:
   - `ReaderType` enum in `src/common/models.py` defines the types of RFID readers (ENTRY, EXIT, WAREHOUSE, HANDHELD, UNKNOWN)
   - `ScanEventType` enum in `src/common/models.py` defines the types of scan events (ENTRY, EXIT, INVENTORY, TRANSFER, UNKNOWN)
   - `ProcessedScanEvent` class includes fields for reader_type, event_type, and classification

2. **Classification Logic**:
   - `EventCategory` enum in `src/processing/classification/event_classifier.py` defines the categories (MOVEMENT, LOCATION_VERIFICATION, HANDHELD_SCAN, UNKNOWN)
   - `ClassificationConfidence` enum provides confidence levels (HIGH, MEDIUM, LOW, UNKNOWN)
   - `EventClassification` class stores the classification result with metadata
   - `EventClassifier` class implements the classification rules:
     - `_movement_rule`: Classifies events from entry/exit readers or with entry/exit event types
     - `_location_verification_rule`: Classifies events from warehouse readers or with inventory event types
     - `_handheld_scan_rule`: Classifies events from handheld readers or with transfer event types

3. **Event Routing**:
   - `RouteConfiguration` in `src/processing/routing/event_router.py` defines routing rules
   - `EventRouter` routes events to appropriate queues based on classification
   - Routes include: rfid.movement, rfid.location_verification, rfid.handheld_scan, rfid.unknown

4. **Integration in Processing Pipeline**:
   - Classification happens in `process_raw_scan_event` method of `AsyncWorker` in `src/workers/async_worker.py`
   - Classification is applied after basic validation and before further processing
   - Classification results are logged and included in metrics

5. **Metrics and Monitoring**:
   - Classification counts are tracked in `EventClassifier.classification_counts`
   - Metrics are available via the `get_metrics` method

The implementation satisfies all acceptance criteria and follows the technical notes from the user story. The classification system is extensible and can accommodate new event types in the future by adding new rules to the `EventClassifier`.