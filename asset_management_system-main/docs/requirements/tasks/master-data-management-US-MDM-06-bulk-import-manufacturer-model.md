# US-MDM-06: Bulk Import Manufacturer and Model Data - Task Breakdown

## User Story
**As a** Asset Data Administrator,  
**I want to** import manufacturer and model data in bulk,  
**So that** I can efficiently set up and maintain large volumes of reference data.

## Acceptance Criteria
- User can upload data using a standardized template
- System validates all imported data
- System identifies and handles potential duplicates
- System provides detailed import results and error reports
- Imported data is immediately available for use

## Backend Tasks

### Database Changes
1. Create an `ImportJob` table to track bulk import operations:
   ```sql
   CREATE TABLE IF NOT EXISTS ImportJob (
     jobId UUID PRIMARY KEY,
     jobType VARCHAR(50) NOT NULL,
     status VARCHAR(20) NOT NULL,
     fileName VARCHAR(255),
     originalFileName VARCHAR(255),
     totalRecords INTEGER DEFAULT 0,
     processedRecords INTEGER DEFAULT 0,
     successRecords INTEGER DEFAULT 0,
     errorRecords INTEGER DEFAULT 0,
     startTime TIMESTAMP,
     endTime TIMESTAMP,
     resultSummary JSONB,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId)
   );
   
   CREATE INDEX idx_import_job_status ON ImportJob(status);
   CREATE INDEX idx_import_job_type ON ImportJob(jobType);
   CREATE INDEX idx_import_job_created_by ON ImportJob(createdBy);
   ```

2. Create an `ImportError` table to track specific import errors:
   ```sql
   CREATE TABLE IF NOT EXISTS ImportError (
     errorId UUID PRIMARY KEY,
     jobId UUID REFERENCES ImportJob(jobId),
     rowNumber INTEGER,
     fieldName VARCHAR(100),
     errorType VARCHAR(50),
     errorMessage TEXT,
     rawData JSONB
   );
   
   CREATE INDEX idx_import_error_job ON ImportError(jobId);
   ```

### API Endpoints

1. Implement API endpoint for uploading import files:
   - **Endpoint**: `POST /api/master/import/upload`
   - **Request**: Multipart form data with file upload
   - **Response Schema**:
     ```json
     {
       "jobId": "uuid",
       "jobType": "string",
       "fileName": "string",
       "originalFileName": "string",
       "status": "string",
       "createdAt": "datetime"
     }
     ```

2. Implement API endpoint for starting the import process:
   - **Endpoint**: `POST /api/master/import/{jobId}/process`
   - **Request Schema**:
     ```json
     {
       "options": {
         "duplicateHandling": "string", // "skip", "update", "error"
         "validateOnly": "boolean"
       }
     }
     ```
   - **Response Schema**:
     ```json
     {
       "jobId": "uuid",
       "status": "string",
       "message": "string"
     }
     ```

3. Implement API endpoint for checking import status:
   - **Endpoint**: `GET /api/master/import/{jobId}/status`
   - **Response Schema**:
     ```json
     {
       "jobId": "uuid",
       "jobType": "string",
       "status": "string",
       "totalRecords": "integer",
       "processedRecords": "integer",
       "successRecords": "integer",
       "errorRecords": "integer",
       "startTime": "datetime",
       "endTime": "datetime",
       "progress": "float" // Percentage complete
     }
     ```

4. Implement API endpoint for retrieving import results:
   - **Endpoint**: `GET /api/master/import/{jobId}/results`
   - **Response Schema**:
     ```json
     {
       "jobId": "uuid",
       "jobType": "string",
       "status": "string",
       "summary": {
         "totalRecords": "integer",
         "successRecords": "integer",
         "errorRecords": "integer",
         "duplicateRecords": "integer",
         "updatedRecords": "integer",
         "newRecords": "integer"
       },
       "errors": [
         {
           "rowNumber": "integer",
           "fieldName": "string",
           "errorType": "string",
           "errorMessage": "string",
           "rawData": "object"
         }
       ]
     }
     ```

5. Implement API endpoint for downloading import templates:
   - **Endpoint**: `GET /api/master/import/templates/{templateType}`
   - **Response**: File download (CSV/Excel)

6. Implement API endpoint for retrieving import history:
   - **Endpoint**: `GET /api/master/import/history`
   - **Query Parameters**:
     - `jobType`: Filter by job type
     - `status`: Filter by status
     - `startDate`: Filter by date range
     - `endDate`: Filter by date range
     - `page`: Page number
     - `pageSize`: Page size
   - **Response Schema**:
     ```json
     {
       "totalCount": "integer",
       "page": "integer",
       "pageSize": "integer",
       "totalPages": "integer",
       "results": [
         {
           "jobId": "uuid",
           "jobType": "string",
           "status": "string",
           "fileName": "string",
           "totalRecords": "integer",
           "successRecords": "integer",
           "errorRecords": "integer",
           "startTime": "datetime",
           "endTime": "datetime",
           "createdBy": {
             "userId": "uuid",
             "name": "string"
           },
           "createdAt": "datetime"
         }
       ]
     }
     ```

### Business Logic

1. Implement file upload and validation service:
   ```python
   def upload_import_file(file, job_type, current_user):
       # Validate file type (CSV, Excel)
       validate_file_type(file)
       
       # Save file to storage
       file_name = f"{generate_uuid()}_{secure_filename(file.filename)}"
       file_path = os.path.join(UPLOAD_FOLDER, file_name)
       file.save(file_path)
       
       # Create import job record
       job_id = generate_uuid()
       job = {
           'jobId': job_id,
           'jobType': job_type,
           'status': 'UPLOADED',
           'fileName': file_path,
           'originalFileName': file.filename,
           'createdBy': current_user.id,
           'createdAt': datetime.now()
       }
       
       db.insert('ImportJob', job)
       
       # Return job info
       return {
           'jobId': job_id,
           'jobType': job_type,
           'fileName': file_path,
           'originalFileName': file.filename,
           'status': 'UPLOADED',
           'createdAt': job['createdAt']
       }
   ```

2. Implement manufacturer import processing service:
   ```python
   def process_manufacturer_import(job_id, options, current_user):
       # Get job info
       job = db.query_one('ImportJob', {'jobId': job_id})
       if not job:
           raise NotFoundError("Import job not found")
       
       if job['status'] != 'UPLOADED':
           raise ValidationError("Job is not in UPLOADED status")
       
       # Update job status
       db.update('ImportJob', {'jobId': job_id}, {
           'status': 'PROCESSING',
           'startTime': datetime.now()
       })
       
       # Process in background task
       background_tasks.add_task(
           _process_manufacturer_import_task,
           job_id,
           job['fileName'],
           options,
           current_user.id
       )
       
       return {
           'jobId': job_id,
           'status': 'PROCESSING',
           'message': 'Import processing started'
       }
   
   async def _process_manufacturer_import_task(job_id, file_path, options, user_id):
       try:
           # Read file
           data = read_import_file(file_path)
           
           # Update total records
           total_records = len(data)
           db.update('ImportJob', {'jobId': job_id}, {
               'totalRecords': total_records
           })
           
           # Initialize counters
           processed = 0
           success = 0
           errors = 0
           duplicates = 0
           updated = 0
           new_records = 0
           
           # Process each row
           for row_num, row in enumerate(data, 1):
               try:
                   # Validate required fields
                   if not row.get('name'):
                       raise ValidationError("Manufacturer name is required")
                   
                   # Check for duplicates
                   existing = db.query_one('Manufacturer', {'name__iexact': row['name']})
                   
                   if existing:
                       duplicates += 1
                       
                       # Handle based on duplicate option
                       if options.get('duplicateHandling') == 'skip':
                           # Skip this record
                           pass
                       elif options.get('duplicateHandling') == 'update':
                           # Update existing record
                           if not options.get('validateOnly'):
                               update_data = {k: v for k, v in row.items() if k != 'name'}
                               update_data['updatedBy'] = user_id
                               update_data['updatedAt'] = datetime.now()
                               
                               db.update('Manufacturer', 
                                        {'manufacturerId': existing['manufacturerId']}, 
                                        update_data)
                           
                           updated += 1
                           success += 1
                       else:
                           # Treat as error
                           raise ValidationError(f"Duplicate manufacturer: {row['name']}")
                   else:
                       # Create new manufacturer
                       if not options.get('validateOnly'):
                           manufacturer_id = generate_uuid()
                           manufacturer_data = {
                               'manufacturerId': manufacturer_id,
                               'name': row['name'],
                               'code': row.get('code'),
                               'contactPerson': row.get('contactPerson'),
                               'contactEmail': row.get('contactEmail'),
                               'contactPhone': row.get('contactPhone'),
                               'website': row.get('website'),
                               'address': row.get('address'),
                               'notes': row.get('notes'),
                               'isActive': row.get('isActive', True),
                               'createdBy': user_id,
                               'updatedBy': user_id
                           }
                           
                           db.insert('Manufacturer', manufacturer_data)
                       
                       new_records += 1
                       success += 1
               
               except Exception as e:
                   # Record error
                   error_id = generate_uuid()
                   error = {
                       'errorId': error_id,
                       'jobId': job_id,
                       'rowNumber': row_num,
                       'errorType': type(e).__name__,
                       'errorMessage': str(e),
                       'rawData': row
                   }
                   
                   db.insert('ImportError', error)
                   errors += 1
               
               finally:
                   processed += 1
                   
                   # Update progress
                   if processed % 10 == 0 or processed == total_records:
                       db.update('ImportJob', {'jobId': job_id}, {
                           'processedRecords': processed,
                           'successRecords': success,
                           'errorRecords': errors
                       })
           
           # Update job with final results
           result_summary = {
               'totalRecords': total_records,
               'successRecords': success,
               'errorRecords': errors,
               'duplicateRecords': duplicates,
               'updatedRecords': updated,
               'newRecords': new_records
           }
           
           db.update('ImportJob', {'jobId': job_id}, {
               'status': 'COMPLETED',
               'endTime': datetime.now(),
               'resultSummary': result_summary
           })
       
       except Exception as e:
           # Update job with failure
           db.update('ImportJob', {'jobId': job_id}, {
               'status': 'FAILED',
               'endTime': datetime.now(),
               'resultSummary': {
                   'error': str(e)
               }
           })
   ```

3. Implement model import processing service (similar to manufacturer import but with manufacturer validation)

4. Implement template generation service:
   ```python
   def generate_manufacturer_template():
       # Create template file
       template_data = [
           {
               'name': 'Example Manufacturer',
               'code': 'MFR001',
               'contactPerson': 'John Doe',
               'contactEmail': 'john@example.com',
               'contactPhone': '123-456-7890',
               'website': 'https://example.com',
               'address': '123 Main St, City, Country',
               'notes': 'Example notes',
               'isActive': True
           }
       ]
       
       # Convert to Excel or CSV
       output = BytesIO()
       df = pd.DataFrame(template_data)
       df.to_excel(output, index=False)
       
       return output.getvalue()
   ```

## Frontend Tasks

### UI Components

1. Create Import File Upload component:
   - Implement file selection and upload
   - Add job type selection (manufacturer, model)
   - Display upload progress
   - Show validation results

2. Create Import Options component:
   - Add duplicate handling options (skip, update, error)
   - Include validate-only option
   - Provide import confirmation button

3. Create Import Progress component:
   - Display real-time progress information
   - Show processing statistics
   - Include cancel button

4. Create Import Results component:
   - Display summary statistics
   - Show error list with details
   - Provide options to download results
   - Include retry or new import buttons

5. Create Import History component:
   - List previous import jobs
   - Show status and summary information
   - Allow viewing detailed results
   - Include filtering and sorting options

### API Integration

1. Implement service for file upload:
   ```typescript
   async function uploadImportFile(file, jobType) {
     try {
       const formData = new FormData();
       formData.append('file', file);
       formData.append('jobType', jobType);
       
       const response = await api.post('/api/master/import/upload', formData, {
         headers: {
           'Content-Type': 'multipart/form-data'
         }
       });
       
       return response.data;
     } catch (error) {
       console.error('Error uploading file:', error);
       throw error;
     }
   }
   ```

2. Implement service for processing import:
   ```typescript
   async function processImport(jobId, options) {
     try {
       const response = await api.post(`/api/master/import/${jobId}/process`, { options });
       return response.data;
     } catch (error) {
       console.error('Error processing import:', error);
       throw error;
     }
   }
   ```

3. Implement service for checking import status:
   ```typescript
   async function checkImportStatus(jobId) {
     try {
       const response = await api.get(`/api/master/import/${jobId}/status`);
       return response.data;
     } catch (error) {
       console.error('Error checking import status:', error);
       throw error;
     }
   }
   ```

4. Implement service for retrieving import results:
   ```typescript
   async function getImportResults(jobId) {
     try {
       const response = await api.get(`/api/master/import/${jobId}/results`);
       return response.data;
     } catch (error) {
       console.error('Error getting import results:', error);
       throw error;
     }
   }
   ```

5. Implement service for downloading templates:
   ```typescript
   async function downloadTemplate(templateType) {
     try {
       const response = await api.get(`/api/master/import/templates/${templateType}`, {
         responseType: 'blob'
       });
       
       // Create download link
       const url = window.URL.createObjectURL(new Blob([response.data]));
       const link = document.createElement('a');
       link.href = url;
       link.setAttribute('download', `${templateType}_template.xlsx`);
       document.body.appendChild(link);
       link.click();
       link.remove();
       
       return true;
     } catch (error) {
       console.error('Error downloading template:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement file upload flow:
   ```typescript
   async function handleFileUpload(file, jobType) {
     try {
       setUploading(true);
       const result = await uploadImportFile(file, jobType);
       setUploading(false);
       setJobId(result.jobId);
       setCurrentStep('options');
     } catch (error) {
       setUploading(false);
       showErrorNotification('Upload failed', error.message);
     }
   }
   ```

2. Implement import processing flow:
   ```typescript
   async function handleStartImport(options) {
     try {
       setProcessing(true);
       await processImport(jobId, options);
       setCurrentStep('progress');
       startStatusPolling(jobId);
     } catch (error) {
       setProcessing(false);
       showErrorNotification('Import failed to start', error.message);
     }
   }
   
   function startStatusPolling(jobId) {
     const interval = setInterval(async () => {
       try {
         const status = await checkImportStatus(jobId);
         setImportStatus(status);
         
         if (['COMPLETED', 'FAILED'].includes(status.status)) {
           clearInterval(interval);
           setCurrentStep('results');
           loadImportResults(jobId);
         }
       } catch (error) {
         console.error('Error polling status:', error);
         clearInterval(interval);
         showErrorNotification('Error checking import status', error.message);
       }
     }, 2000); // Poll every 2 seconds
     
     setStatusPollingInterval(interval);
   }
   ```

3. Implement template download flow:
   ```typescript
   async function handleDownloadTemplate(templateType) {
     try {
       setDownloading(true);
       await downloadTemplate(templateType);
       setDownloading(false);
     } catch (error) {
       setDownloading(false);
       showErrorNotification('Download failed', error.message);
     }
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Manufacturer and Model entities must be fully implemented
- File storage system must be configured for storing uploaded files
- Background task processing system must be in place
- User authentication and authorization system must be in place

### Cross-team Dependencies
- UI/UX team must provide design mockups for the import interface
- Database team must ensure proper indexing for efficient duplicate checking
- Integration team must provide specifications for any external system data formats