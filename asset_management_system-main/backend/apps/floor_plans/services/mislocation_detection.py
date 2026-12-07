"""
Mislocation detection services for RFID integration.
"""

from typing import List, Dict, Tuple, Optional, Any
from django.db import models, transaction
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from datetime import timedelta

from .spatial_calculations import SpatialCalculationService


class MislocationDetectionService:
    """
    Service for detecting and managing asset mislocations via RFID.
    """
    
    @staticmethod
    def detect_asset_mislocations(rfid_detection_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process RFID detection events and identify mislocations.
        
        Args:
            rfid_detection_data: Dict containing detection information
                - reader_id: RFID reader ID
                - epc_id: Asset EPC ID
                - timestamp: Detection timestamp
                - signal_strength: Optional signal strength
                
        Returns:
            Dict with detection results
        """
        from apps.assets.models import Asset
        from apps.rfid.models import Reader
        from apps.floor_plans.models import AssetMislocationEvent
        
        results = {
            'mislocation_detected': False,
            'asset_id': None,
            'expected_location': None,
            'detected_location': None,
            'severity': 'low',
            'event_id': None,
            'errors': []
        }
        
        try:
            # Find asset by EPC ID
            asset = Asset.objects.filter(
                rfid_epc_id=rfid_detection_data.get('epc_id')
            ).first()
            
            if not asset:
                results['errors'].append(f"Asset not found for EPC ID: {rfid_detection_data.get('epc_id')}")
                return results
            
            results['asset_id'] = str(asset.id)
            
            # Find RFID reader (Reader.objects is company-scoped and already excludes
            # soft-deleted readers by default - it no longer has a separate is_active flag)
            reader = Reader.objects.filter(
                device_id=rfid_detection_data.get('reader_id')
            ).first()
            
            if not reader:
                results['errors'].append(f"Reader not found: {rfid_detection_data.get('reader_id')}")
                return results
            
            # Get expected and detected locations
            expected_location = asset.location
            detected_location = reader.location_mapping or reader.location
            
            if not expected_location:
                results['errors'].append("Asset has no assigned location")
                return results
            
            if not detected_location:
                results['errors'].append("Reader has no location mapping")
                return results
            
            results['expected_location'] = expected_location.name
            results['detected_location'] = detected_location.name
            
            # Check if locations match or are in hierarchy
            is_mislocated = MislocationDetectionService._is_asset_mislocated(
                asset, expected_location, detected_location, rfid_detection_data
            )
            
            if is_mislocated:
                # Apply detection rules and grace periods
                should_create_event = MislocationDetectionService._should_create_mislocation_event(
                    asset, expected_location, detected_location, rfid_detection_data
                )
                
                if should_create_event:
                    # Determine severity
                    severity = MislocationDetectionService._calculate_mislocation_severity(
                        asset, expected_location, detected_location
                    )
                    
                    # Create mislocation event
                    event = MislocationDetectionService._create_mislocation_event(
                        asset, expected_location, detected_location, reader, 
                        rfid_detection_data, severity
                    )
                    
                    results.update({
                        'mislocation_detected': True,
                        'severity': severity,
                        'event_id': str(event.id)
                    })
            
            return results
            
        except Exception as e:
            results['errors'].append(f"Detection error: {str(e)}")
            return results
    
    @staticmethod
    def _is_asset_mislocated(asset, expected_location, detected_location, detection_data) -> bool:
        """
        Determine if an asset is mislocated based on location hierarchy and rules.
        
        Args:
            asset: Asset instance
            expected_location: Expected Location instance
            detected_location: Detected Location instance
            detection_data: RFID detection data
            
        Returns:
            bool: True if asset is mislocated
        """
        # Exact match - not mislocated
        if expected_location.id == detected_location.id:
            return False
        
        # Check if detected location is in the expected location hierarchy
        current_location = detected_location
        while current_location:
            if current_location.id == expected_location.id:
                return False  # Detected location is child of expected - OK
            current_location = current_location.parent_location
        
        # Check if expected location is in the detected location hierarchy
        current_location = expected_location
        while current_location:
            if current_location.id == detected_location.id:
                return False  # Expected location is child of detected - OK
            current_location = current_location.parent_location
        
        # Apply tolerance rules based on asset and location types
        tolerance_result = MislocationDetectionService._apply_tolerance_rules(
            asset, expected_location, detected_location, detection_data
        )
        
        return not tolerance_result['within_tolerance']
    
    @staticmethod
    def _apply_tolerance_rules(asset, expected_location, detected_location, detection_data) -> Dict[str, Any]:
        """
        Apply tolerance rules to determine if mislocation is within acceptable limits.
        
        Args:
            asset: Asset instance
            expected_location: Expected Location instance
            detected_location: Detected Location instance
            detection_data: RFID detection data
            
        Returns:
            Dict with tolerance analysis results
        """
        from apps.rfid.models import RFIDDetectionRule
        
        # Find applicable detection rules
        rules = RFIDDetectionRule.objects.filter(
            is_active=True
        ).filter(
            models.Q(asset_type__isnull=True)
        ).filter(
            models.Q(location_type__isnull=True) |
            models.Q(location_type=expected_location.location_type)
        )
        
        # Use most specific rule or default values
        rule = rules.first()
        
        if rule:
            tolerance_meters = float(rule.tolerance_zone_meters)
            grace_period_minutes = rule.grace_period_minutes
        else:
            # Default tolerance values
            tolerance_meters = 5.0
            grace_period_minutes = 5
        
        # Calculate distance between locations (simplified - would need actual coordinates)
        # For now, assume different locations are beyond tolerance
        distance_meters = 100.0  # Placeholder - implement actual distance calculation
        
        within_tolerance = distance_meters <= tolerance_meters
        
        return {
            'within_tolerance': within_tolerance,
            'distance_meters': distance_meters,
            'tolerance_meters': tolerance_meters,
            'grace_period_minutes': grace_period_minutes,
            'rule_applied': rule.name if rule else 'default'
        }
    
    @staticmethod
    def _should_create_mislocation_event(asset, expected_location, detected_location, detection_data) -> bool:
        """
        Determine if a mislocation event should be created based on grace periods and existing events.
        
        Args:
            asset: Asset instance
            expected_location: Expected Location instance
            detected_location: Detected Location instance
            detection_data: RFID detection data
            
        Returns:
            bool: True if event should be created
        """
        from apps.floor_plans.models import AssetMislocationEvent
        
        # Check for existing unresolved mislocation events
        existing_event = AssetMislocationEvent.objects.filter(
            asset=asset,
            is_resolved=False,
            detection_timestamp__gte=timezone.now() - timedelta(hours=24)
        ).first()
        
        if existing_event:
            # Update existing event timestamp
            existing_event.detection_timestamp = timezone.now()
            existing_event.save(update_fields=['detection_timestamp'])
            return False
        
        # Apply grace period - check if asset has been consistently detected in wrong location
        grace_period_minutes = 5  # Default or from rules
        
        # For now, create event immediately - in production, implement grace period logic
        return True
    
    @staticmethod
    def _calculate_mislocation_severity(asset, expected_location, detected_location) -> str:
        """
        Calculate the severity level of a mislocation event.
        
        Args:
            asset: Asset instance
            expected_location: Expected Location instance
            detected_location: Detected Location instance
            
        Returns:
            str: Severity level ('low', 'medium', 'high', 'critical')
        """
        # Base severity on asset type and location sensitivity
        severity = 'medium'  # Default
        
        # High-value assets get higher severity
        if asset.purchase_value and asset.purchase_value > 10000:
            severity = 'high'
        
        # Critical locations (like secure areas) get higher severity
        if expected_location.location_type in ['secure', 'restricted', 'critical']:
            severity = 'critical'
        
        # Assets detected in completely different sites get higher severity
        if (expected_location.site_id != detected_location.site_id):
            severity = 'critical'
        
        return severity
    
    @staticmethod
    def _create_mislocation_event(asset, expected_location, detected_location, reader, 
                                detection_data, severity):
        """
        Create a new mislocation event record.
        
        Args:
            asset: Asset instance
            expected_location: Expected Location instance
            detected_location: Detected Location instance
            reader: RFID Reader instance
            detection_data: RFID detection data
            severity: Severity level string
            
        Returns:
            AssetMislocationEvent instance
        """
        from apps.floor_plans.models import AssetMislocationEvent
        
        event = AssetMislocationEvent.objects.create(
            asset=asset,
            expected_location=expected_location,
            detected_location=detected_location,
            rfid_reader=reader,
            detection_timestamp=timezone.now(),
            severity_level=severity,
            is_resolved=False
        )
        
        # Trigger notifications
        MislocationDetectionService._trigger_mislocation_notifications(event)
        
        return event
    
    @staticmethod
    def _trigger_mislocation_notifications(event):
        """
        Trigger notifications for mislocation events.
        
        Args:
            event: AssetMislocationEvent instance
        """
        # Placeholder for notification system integration
        # In production, this would:
        # 1. Send email notifications to asset managers
        # 2. Create in-app notifications
        # 3. Send SMS for critical mislocations
        # 4. Log to audit system
        pass
    
    @staticmethod
    def resolve_mislocation(event_id: str, resolution_method: str, notes: str = None, 
                          resolved_by=None) -> Dict[str, Any]:
        """
        Resolve a mislocation event.
        
        Args:
            event_id: Mislocation event ID
            resolution_method: How the mislocation was resolved
            notes: Optional resolution notes
            resolved_by: User who resolved the event
            
        Returns:
            Dict with resolution results
        """
        from apps.floor_plans.models import AssetMislocationEvent
        
        try:
            event = AssetMislocationEvent.objects.get(id=event_id, is_resolved=False)
            
            # Resolve the event
            event.resolve(
                method=resolution_method,
                notes=notes,
                resolved_by=resolved_by
            )
            
            # Update asset location if needed
            if resolution_method == 'location_updated':
                event.asset.location = event.detected_location
                event.asset.save(update_fields=['location'])
            
            return {
                'success': True,
                'event_id': str(event.id),
                'resolution_method': resolution_method,
                'resolved_at': event.resolved_timestamp.isoformat()
            }
            
        except AssetMislocationEvent.DoesNotExist:
            return {
                'success': False,
                'error': 'Mislocation event not found or already resolved'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def get_mislocation_analytics(location=None, time_range_days=30) -> Dict[str, Any]:
        """
        Generate analytics for mislocation events.
        
        Args:
            location: Optional location to filter by
            time_range_days: Number of days to analyze
            
        Returns:
            Dict with analytics data
        """
        from apps.floor_plans.models import AssetMislocationEvent
        from django.db.models import Count, Avg, Q
        
        # Base queryset
        queryset = AssetMislocationEvent.objects.filter(
            detection_timestamp__gte=timezone.now() - timedelta(days=time_range_days)
        )
        
        if location:
            queryset = queryset.filter(
                Q(expected_location=location) | Q(detected_location=location)
            )
        
        # Calculate metrics
        total_events = queryset.count()
        resolved_events = queryset.filter(is_resolved=True).count()
        unresolved_events = total_events - resolved_events
        
        # Resolution time analysis
        resolved_queryset = queryset.filter(is_resolved=True, resolved_timestamp__isnull=False)
        avg_resolution_hours = 0
        
        if resolved_queryset.exists():
            resolution_times = []
            for event in resolved_queryset:
                if event.resolved_timestamp and event.detection_timestamp:
                    duration = event.resolved_timestamp - event.detection_timestamp
                    resolution_times.append(duration.total_seconds() / 3600)
            
            if resolution_times:
                avg_resolution_hours = sum(resolution_times) / len(resolution_times)
        
        # Severity breakdown
        severity_breakdown = queryset.values('severity_level').annotate(
            count=Count('id')
        ).order_by('severity_level')
        
        # Top mislocated assets
        top_assets = queryset.values(
            'asset__id', 'asset__asset_name'
        ).annotate(
            mislocation_count=Count('id')
        ).order_by('-mislocation_count')[:10]
        
        # Frequent mislocation locations
        frequent_locations = queryset.values(
            'expected_location__id', 'expected_location__name'
        ).annotate(
            mislocation_count=Count('id')
        ).order_by('-mislocation_count')[:10]
        
        return {
            'summary': {
                'total_events': total_events,
                'resolved_events': resolved_events,
                'unresolved_events': unresolved_events,
                'resolution_rate': (resolved_events / total_events * 100) if total_events > 0 else 0,
                'avg_resolution_hours': round(avg_resolution_hours, 2)
            },
            'severity_breakdown': list(severity_breakdown),
            'top_mislocated_assets': list(top_assets),
            'frequent_mislocation_locations': list(frequent_locations),
            'time_range_days': time_range_days
        }
    
    @staticmethod
    def bulk_resolve_mislocations(event_ids: List[str], resolution_method: str, 
                                notes: str = None, resolved_by=None) -> Dict[str, Any]:
        """
        Resolve multiple mislocation events in bulk.
        
        Args:
            event_ids: List of mislocation event IDs
            resolution_method: How the mislocations were resolved
            notes: Optional resolution notes
            resolved_by: User who resolved the events
            
        Returns:
            Dict with bulk resolution results
        """
        from apps.floor_plans.models import AssetMislocationEvent
        
        results = {
            'resolved_count': 0,
            'failed_count': 0,
            'errors': []
        }
        
        with transaction.atomic():
            for event_id in event_ids:
                try:
                    result = MislocationDetectionService.resolve_mislocation(
                        event_id, resolution_method, notes, resolved_by
                    )
                    
                    if result['success']:
                        results['resolved_count'] += 1
                    else:
                        results['failed_count'] += 1
                        results['errors'].append({
                            'event_id': event_id,
                            'error': result['error']
                        })
                        
                except Exception as e:
                    results['failed_count'] += 1
                    results['errors'].append({
                        'event_id': event_id,
                        'error': str(e)
                    })
        
        return results