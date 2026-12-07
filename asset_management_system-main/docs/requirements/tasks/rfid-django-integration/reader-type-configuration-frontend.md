# Reader Type Configuration - Frontend Tasks

## Overview

This document outlines the frontend tasks required to implement the Reader Type Configuration functionality as described in the user story US-RFID-DJANGO-31. The implementation will allow administrators to configure RFID reader types (Entry/Exit/Other) through the web and mobile interfaces.

## User Story Reference

**US-RFID-DJANGO-31: Reader Type Configuration**

As an administrator, I want to configure the type of RFID reader (Entry/Exit/Other), so that the system can correctly interpret and process the RFID data based on the reader's purpose.

## Frontend Tasks

### UI Components

1. **Reader Type Dropdown Component**
   - Create a reusable dropdown component for Reader Type selection
   - Include options: Entry / Exit / Other
   - Implement validation and error handling
   - Example implementation:
     ```jsx
     const ReaderTypeDropdown = ({ value, onChange, error }) => {
       const readerTypes = [
         { value: 'ENTRY', label: 'Entry' },
         { value: 'EXIT', label: 'Exit' },
         { value: 'OTHER', label: 'Other' },
       ];
       
       return (
         <FormControl fullWidth error={!!error}>
           <InputLabel>Reader Type</InputLabel>
           <Select
             value={value}
             onChange={onChange}
             label="Reader Type"
           >
             {readerTypes.map(type => (
               <MenuItem key={type.value} value={type.value}>
                 {type.label}
               </MenuItem>
             ))}
           </Select>
           {error && <FormHelperText>{error}</FormHelperText>}
         </FormControl>
       );
     };
     ```

2. **Reader Type Information Component**
   - Create an information component to display help text about reader types
   - Include tooltips explaining the purpose of each reader type
   - Example implementation:
     ```jsx
     const ReaderTypeInfo = () => {
       return (
         <InfoCard>
           <Typography variant="subtitle1">Reader Types:</Typography>
           <List>
             <ListItem>
               <ListItemText 
                 primary="Entry" 
                 secondary="Tracks assets entering a location" 
               />
             </ListItem>
             <ListItem>
               <ListItemText 
                 primary="Exit" 
                 secondary="Tracks assets leaving a location" 
               />
             </ListItem>
             <ListItem>
               <ListItemText 
                 primary="Other" 
                 secondary="Tracks asset presence without entry/exit context" 
               />
             </ListItem>
           </List>
         </InfoCard>
       );
     };
     ```

### API Integration

1. **Reader API Service Updates**
   - Update the Reader API service to include the reader_type field
   - Example implementation:
     ```jsx
     // readerService.js
     export const createReader = (readerData) => {
       return api.post('/api/readers/', {
         ...readerData,
         reader_type: readerData.reader_type || 'OTHER',
       });
     };
     
     export const updateReader = (readerId, readerData) => {
       return api.put(`/api/readers/${readerId}/`, {
         ...readerData,
         reader_type: readerData.reader_type || 'OTHER',
       });
     };
     ```

2. **Redux Integration (if applicable)**
   - Update reader-related Redux actions and reducers to handle the reader_type field
   - Example implementation:
     ```jsx
     // readerActions.js
     export const updateReaderType = (readerId, readerType) => async (dispatch) => {
       try {
         dispatch({ type: 'UPDATE_READER_TYPE_REQUEST' });
         const response = await readerService.updateReader(readerId, { reader_type: readerType });
         dispatch({ 
           type: 'UPDATE_READER_TYPE_SUCCESS', 
           payload: { id: readerId, reader_type: readerType } 
         });
         return response;
       } catch (error) {
         dispatch({ type: 'UPDATE_READER_TYPE_FAILURE', error });
         throw error;
       }
     };
     
     // readerReducer.js
     case 'UPDATE_READER_TYPE_SUCCESS':
       return {
         ...state,
         readers: state.readers.map(reader => 
           reader.id === action.payload.id 
             ? { ...reader, reader_type: action.payload.reader_type } 
             : reader
         ),
       };
     ```

### Form Integration

1. **Reader Creation Form**
   - Add Reader Type dropdown to the reader creation form
   - Set default value to 'OTHER'
   - Add validation to ensure a reader type is selected
   - Example implementation:
     ```jsx
     const CreateReaderForm = ({ onSubmit }) => {
       const [formData, setFormData] = useState({
         name: '',
         device_id: '',
         ip_address: '',
         port: '',
         key: '',
         location: '',
         reader_type: 'OTHER',
       });
       
       // Form handling logic...
       
       return (
         <form onSubmit={handleSubmit}>
           {/* Other form fields... */}
           
           <ReaderTypeDropdown
             value={formData.reader_type}
             onChange={(e) => setFormData({ ...formData, reader_type: e.target.value })}
             error={errors.reader_type}
           />
           
           <Button type="submit" variant="contained" color="primary">
             Create Reader
           </Button>
         </form>
       );
     };
     ```

2. **Reader Edit Form**
   - Add Reader Type dropdown to the reader edit form
   - Populate with the current reader type value
   - Add validation to ensure a reader type is selected
   - Example implementation:
     ```jsx
     const EditReaderForm = ({ reader, onSubmit }) => {
       const [formData, setFormData] = useState({
         name: reader.name,
         device_id: reader.device_id,
         ip_address: reader.ip_address,
         port: reader.port,
         key: reader.key,
         location: reader.location,
         reader_type: reader.reader_type || 'OTHER',
       });
       
       // Form handling logic...
       
       return (
         <form onSubmit={handleSubmit}>
           {/* Other form fields... */}
           
           <ReaderTypeDropdown
             value={formData.reader_type}
             onChange={(e) => setFormData({ ...formData, reader_type: e.target.value })}
             error={errors.reader_type}
           />
           
           <Button type="submit" variant="contained" color="primary">
             Update Reader
           </Button>
         </form>
       );
     };
     ```

### List and Detail Views

1. **Reader List View**
   - Add Reader Type column to the reader list table
   - Add filtering capability by reader type
   - Example implementation:
     ```jsx
     const ReaderListView = () => {
       const [filters, setFilters] = useState({
         reader_type: '',
       });
       
       // Fetch and filter logic...
       
       return (
         <div>
           <FilterBar>
             <ReaderTypeDropdown
               value={filters.reader_type}
               onChange={(e) => setFilters({ ...filters, reader_type: e.target.value })}
               includeEmpty={true}
             />
             <Button onClick={applyFilters}>Apply Filters</Button>
           </FilterBar>
           
           <Table>
             <TableHead>
               <TableRow>
                 <TableCell>Name</TableCell>
                 <TableCell>Device ID</TableCell>
                 <TableCell>Location</TableCell>
                 <TableCell>Reader Type</TableCell>
                 <TableCell>Actions</TableCell>
               </TableRow>
             </TableHead>
             <TableBody>
               {readers.map(reader => (
                 <TableRow key={reader.id}>
                   <TableCell>{reader.name}</TableCell>
                   <TableCell>{reader.device_id}</TableCell>
                   <TableCell>{reader.location}</TableCell>
                   <TableCell>{reader.reader_type}</TableCell>
                   <TableCell>
                     <IconButton onClick={() => handleEdit(reader.id)}>
                       <EditIcon />
                     </IconButton>
                   </TableCell>
                 </TableRow>
               ))}
             </TableBody>
           </Table>
         </div>
       );
     };
     ```

2. **Reader Detail View**
   - Add Reader Type field to the reader detail view
   - Add ability to edit the reader type from the detail view
   - Example implementation:
     ```jsx
     const ReaderDetailView = ({ readerId }) => {
       const [reader, setReader] = useState(null);
       const [editing, setEditing] = useState(false);
       
       // Fetch and update logic...
       
       return (
         <div>
           <Card>
             <CardHeader title="Reader Details" />
             <CardContent>
               {/* Other reader details... */}
               
               <Typography variant="subtitle1">Reader Type:</Typography>
               {editing ? (
                 <ReaderTypeDropdown
                   value={formData.reader_type}
                   onChange={(e) => setFormData({ ...formData, reader_type: e.target.value })}
                 />
               ) : (
                 <Typography>{reader.reader_type}</Typography>
               )}
             </CardContent>
             <CardActions>
               {editing ? (
                 <>
                   <Button onClick={handleSave}>Save</Button>
                   <Button onClick={() => setEditing(false)}>Cancel</Button>
                 </>
               ) : (
                 <Button onClick={() => setEditing(true)}>Edit</Button>
               )}
             </CardActions>
           </Card>
           
           <ReaderTypeInfo />
         </div>
       );
     };
     ```

### Mobile Implementation

1. **Mobile Reader Type Selection**
   - Implement Reader Type selection in the mobile app
   - Use native dropdown/picker components
   - Ensure consistent validation with web version
   - Example implementation (React Native):
     ```jsx
     import { Picker } from '@react-native-picker/picker';
     
     const MobileReaderTypeDropdown = ({ value, onValueChange, error }) => {
       return (
         <View>
           <Text>Reader Type</Text>
           <Picker
             selectedValue={value}
             onValueChange={onValueChange}
           >
             <Picker.Item label="Entry" value="ENTRY" />
             <Picker.Item label="Exit" value="EXIT" />
             <Picker.Item label="Other" value="OTHER" />
           </Picker>
           {error && <Text style={{ color: 'red' }}>{error}</Text>}
         </View>
       );
     };
     ```

2. **Mobile Reader Forms**
   - Add Reader Type selection to mobile reader creation and edit forms
   - Ensure consistent validation with web version
   - Example implementation (React Native):
     ```jsx
     const MobileCreateReaderForm = ({ onSubmit }) => {
       const [formData, setFormData] = useState({
         name: '',
         device_id: '',
         ip_address: '',
         port: '',
         key: '',
         location: '',
         reader_type: 'OTHER',
       });
       
       // Form handling logic...
       
       return (
         <View>
           {/* Other form fields... */}
           
           <MobileReaderTypeDropdown
             value={formData.reader_type}
             onValueChange={(value) => setFormData({ ...formData, reader_type: value })}
             error={errors.reader_type}
           />
           
           <Button title="Create Reader" onPress={handleSubmit} />
         </View>
       );
     };
     ```

### Testing

1. **Unit Tests**
   - Write unit tests for the Reader Type dropdown component
   - Test validation logic
   - Test default value handling

2. **Integration Tests**
   - Write integration tests for the reader forms with Reader Type selection
   - Test API integration for creating and updating readers with reader types

3. **End-to-End Tests**
   - Write end-to-end tests for the complete reader management flow
   - Test filtering by reader type in the list view

## Dependencies

- Reader Registration and Management UI must be implemented
- API endpoints for reader management must be implemented
- Location selection UI must be implemented

## Assumptions

- The system already has a reader management interface
- The system uses a component library (like Material-UI for web or React Native components for mobile)
- The system has a consistent form validation approach

## Notes

- The Reader Type field should be prominently displayed in the reader management interface
- Help text should be provided to explain the purpose of each reader type
- The mobile implementation should maintain feature parity with the web version