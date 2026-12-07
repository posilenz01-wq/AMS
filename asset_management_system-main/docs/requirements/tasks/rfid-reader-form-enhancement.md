# RFID Reader Form Enhancement

## Overview

This task involves enhancing the original RFID Reader form (`frontend/src/pages/RFID/components/ReaderForm/index.tsx`) with valuable fields from the duplicate implementation (`frontend/src/pages/RFIDManagement/components/ReaderForm.tsx`).

## Backend Tasks

### 1. Update Reader Model

Add the following fields to the Reader model in `backend/apps/rfid/models.py`:

```python
# Network fields
mac_address = models.CharField(_("MAC Address"), max_length=17, blank=True, null=True)

# Hardware details
firmware_version = models.CharField(_("Firmware Version"), max_length=50, blank=True, null=True)
model_number = models.CharField(_("Model Number"), max_length=50, blank=True, null=True)
manufacturer = models.CharField(_("Manufacturer"), max_length=100, blank=True, null=True)
description = models.TextField(_("Description"), blank=True, null=True)

# Scan configuration
scan_interval = models.PositiveIntegerField(_("Scan Interval (seconds)"), default=5)
debounce_time = models.PositiveIntegerField(_("Debounce Time (seconds)"), default=2)
threshold_time = models.PositiveIntegerField(_("Threshold Time (seconds)"), default=10)
```

### 2. Create Migration

Generate a migration file for the model changes:

```bash
python manage.py makemigrations rfid
```

### 3. Update Serializer

Update the ReaderSerializer in `backend/apps/rfid/serializers.py` to include the new fields:

```python
class ReaderSerializer(serializers.ModelSerializer):
    """
    Serializer for the Reader model.
    """
    location_name = serializers.CharField(source='location.name', read_only=True)
    reader_type_code = serializers.CharField(source='reader_type.code', read_only=True)
    reader_type_name = serializers.CharField(source='reader_type.name', read_only=True)
    
    class Meta:
        model = Reader
        fields = [
            'id', 'name', 'device_id', 'ip_address', 'port', 'mac_address',
            'firmware_version', 'model_number', 'manufacturer', 'description',
            'scan_interval', 'debounce_time', 'threshold_time',
            'auth_key_created_at', 'auth_key_expires_at', 'last_auth_time',
            'is_revoked', 'revoked_at', 'revoked_reason',
            'location', 'location_name', 'reader_type', 'reader_type_code', 'reader_type_name',
            'is_active', 'last_seen', 'company', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'auth_key_created_at', 'auth_key_expires_at', 'last_auth_time',
            'is_revoked', 'revoked_at', 'last_seen', 'created_at', 'updated_at'
        ]
```

## Frontend Tasks

### 1. Update ReaderForm Component

Enhance the original ReaderForm component in `frontend/src/pages/RFID/components/ReaderForm/index.tsx`:

#### 1.1 Update Imports

```typescript
import React, { useState, useEffect, useCallback } from 'react';
import { useSelector } from 'react-redux';
import api from '../../../../services/api';
import { 
  Box, 
  Button, 
  Card, 
  CardContent, 
  CircularProgress, 
  Divider, 
  FormControl, 
  FormHelperText, 
  Grid, 
  InputLabel, 
  MenuItem, 
  Select, 
  TextField, 
  Typography,
  Switch,
  FormControlLabel
} from '@mui/material';
import { 
  Save as SaveIcon, 
  ArrowBack as ArrowBackIcon
} from '@mui/icons-material';
import { Link, useParams, useNavigate } from 'react-router-dom';
import rfidService, { Reader, ReaderType } from '../../../../services/rfidService';
import toast from '../../../../utils/toast';
```

#### 1.2 Update Reader Interface

Update the Reader interface in `services/rfidService.ts` to include the new fields:

```typescript
export interface Reader {
  id?: string;
  name: string;
  device_id: string;
  ip_address?: string;
  port?: number | null;
  mac_address?: string;
  firmware_version?: string;
  model_number?: string;
  manufacturer?: string;
  description?: string;
  scan_interval?: number;
  debounce_time?: number;
  threshold_time?: number;
  location?: string | null;
  reader_type: string;
  is_active: boolean;
  company?: string;
}
```

#### 1.3 Update Form State

```typescript
const [formData, setFormData] = useState<Partial<Reader>>({
  name: '',
  device_id: '',
  ip_address: '',
  port: null,
  mac_address: '',
  firmware_version: '',
  model_number: '',
  manufacturer: '',
  description: '',
  scan_interval: 5,
  debounce_time: 2,
  threshold_time: 10,
  location: null,
  reader_type: 'OTHER',
  is_active: true,
  company: companyId
});
```

#### 1.4 Update fetchReader Function

```typescript
const fetchReader = async (readerId: string) => {
  try {
    setLoading(true);
    const data = await rfidService.getReaderById(readerId);
    setFormData({
      name: data.name,
      device_id: data.device_id,
      ip_address: data.ip_address,
      port: data.port,
      mac_address: data.mac_address || '',
      firmware_version: data.firmware_version || '',
      model_number: data.model_number || '',
      manufacturer: data.manufacturer || '',
      description: data.description || '',
      scan_interval: data.scan_interval || 5,
      debounce_time: data.debounce_time || 2,
      threshold_time: data.threshold_time || 10,
      location: data.location,
      reader_type: data.reader_type,
      is_active: data.is_active
    });
  } catch (error) {
    console.error('Error fetching reader:', error);
    toast.error('Failed to fetch reader details');
  } finally {
    setLoading(false);
  }
};
```

#### 1.5 Add New Form Fields

Add the following sections to the form:

```tsx
{/* Network Configuration */}
<Grid item xs={12}>
  <Typography variant="h6" gutterBottom>
    Network Configuration
  </Typography>
</Grid>

<Grid item xs={12} md={4}>
  <TextField
    fullWidth
    label="IP Address"
    name="ip_address"
    value={formData.ip_address || ''}
    onChange={handleChange}
    error={!!errors.ip_address}
    helperText={errors.ip_address || 'Optional: IP address of the reader'}
  />
</Grid>

<Grid item xs={12} md={4}>
  <TextField
    fullWidth
    label="Port"
    name="port"
    type="number"
    value={formData.port || ''}
    onChange={handleChange}
    error={!!errors.port}
    helperText={errors.port || 'Optional: Port number for the reader'}
    inputProps={{ min: 1, max: 65535 }}
  />
</Grid>

<Grid item xs={12} md={4}>
  <TextField
    fullWidth
    label="MAC Address"
    name="mac_address"
    value={formData.mac_address || ''}
    onChange={handleChange}
    helperText="Optional: MAC address of the reader"
  />
</Grid>

{/* Hardware Details */}
<Grid item xs={12}>
  <Typography variant="h6" gutterBottom>
    Hardware Details
  </Typography>
</Grid>

<Grid item xs={12} md={6}>
  <TextField
    fullWidth
    label="Firmware Version"
    name="firmware_version"
    value={formData.firmware_version || ''}
    onChange={handleChange}
    helperText="Optional: Firmware version of the reader"
  />
</Grid>

<Grid item xs={12} md={6}>
  <TextField
    fullWidth
    label="Model Number"
    name="model_number"
    value={formData.model_number || ''}
    onChange={handleChange}
    helperText="Optional: Model number of the reader"
  />
</Grid>

<Grid item xs={12} md={6}>
  <TextField
    fullWidth
    label="Manufacturer"
    name="manufacturer"
    value={formData.manufacturer || ''}
    onChange={handleChange}
    helperText="Optional: Manufacturer of the reader"
  />
</Grid>

<Grid item xs={12} md={6}>
  <TextField
    fullWidth
    label="Description"
    name="description"
    multiline
    rows={2}
    value={formData.description || ''}
    onChange={handleChange}
    helperText="Optional: Additional details about the reader"
  />
</Grid>

{/* Scan Configuration */}
<Grid item xs={12}>
  <Typography variant="h6" gutterBottom>
    Scan Configuration
  </Typography>
</Grid>

<Grid item xs={12} md={4}>
  <TextField
    fullWidth
    label="Scan Interval (seconds)"
    name="scan_interval"
    type="number"
    value={formData.scan_interval || 5}
    onChange={handleChange}
    helperText="Time between scans"
    inputProps={{ min: 1, max: 3600 }}
  />
</Grid>

<Grid item xs={12} md={4}>
  <TextField
    fullWidth
    label="Debounce Time (seconds)"
    name="debounce_time"
    type="number"
    value={formData.debounce_time || 2}
    onChange={handleChange}
    helperText="Minimum time between duplicate scans"
    inputProps={{ min: 0, max: 60 }}
  />
</Grid>

<Grid item xs={12} md={4}>
  <TextField
    fullWidth
    label="Threshold Time (seconds)"
    name="threshold_time"
    type="number"
    value={formData.threshold_time || 10}
    onChange={handleChange}
    helperText="Time threshold for scan processing"
    inputProps={{ min: 0, max: 3600 }}
  />
</Grid>
```

### 2. Update Form Validation

Add validation for the new fields:

```typescript
const validateForm = (): boolean => {
  const newErrors: Record<string, string> = {};
  
  if (!formData.name) {
    newErrors.name = 'Name is required';
  }
  
  if (!formData.device_id) {
    newErrors.device_id = 'Device ID is required';
  }
  
  if (formData.ip_address && !/^(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$/.test(formData.ip_address)) {
    newErrors.ip_address = 'Invalid IP address format';
  }
  
  if (formData.port !== null && (formData.port < 1 || formData.port > 65535)) {
    newErrors.port = 'Port must be between 1 and 65535';
  }
  
  if (formData.mac_address && !/^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$/.test(formData.mac_address)) {
    newErrors.mac_address = 'Invalid MAC address format';
  }
  
  if (formData.scan_interval !== undefined && (formData.scan_interval < 1 || formData.scan_interval > 3600)) {
    newErrors.scan_interval = 'Scan interval must be between 1 and 3600 seconds';
  }
  
  if (formData.debounce_time !== undefined && (formData.debounce_time < 0 || formData.debounce_time > 60)) {
    newErrors.debounce_time = 'Debounce time must be between 0 and 60 seconds';
  }
  
  if (formData.threshold_time !== undefined && (formData.threshold_time < 0 || formData.threshold_time > 3600)) {
    newErrors.threshold_time = 'Threshold time must be between 0 and 3600 seconds';
  }
  
  setErrors(newErrors);
  return Object.keys(newErrors).length === 0;
};
```

## Dependencies & Assumptions

- The backend API must be updated before the frontend changes to support the new fields
- The rfidService.ts file needs to be updated to include the new fields in the Reader interface
- The existing RFID Reader functionality should continue to work without interruption
- No changes to the database schema beyond adding the new fields are required

## Testing

1. Verify that existing readers can still be viewed and edited
2. Create a new reader with the additional fields and verify they are saved correctly
3. Edit an existing reader to add values for the new fields
4. Verify that the validation works correctly for the new fields
5. Ensure that the original functionality continues to work as expected