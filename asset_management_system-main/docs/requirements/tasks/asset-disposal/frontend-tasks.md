# Asset Disposal Workflow Integration - Frontend Tasks

## Overview
This document outlines the frontend tasks required to implement the asset disposal functionality with workflow integration. The goal is to create a user-friendly interface for initiating asset disposals, tracking their approval status, and managing disposed assets.

## Current Implementation Status
- Basic workflow UI components exist (approval status, history, etc.)
- Asset transfer UI components can be used as reference
- Redux store structure for workflow management is in place
- API services for workflow interaction are available

## Implementation Gaps
- No Redux actions/reducers for asset disposal
- No API services for asset disposal
- No form components for asset disposal
- No integration with workflow status tracking for asset disposal

## Frontend Tasks

### 1. API and State Management

#### Task F-ADS-04: Create Asset Disposal API Service
- **Task**: Create an API service for asset disposal operations
- **Description**: Implement a service that handles API calls for asset disposal operations.
- **Implementation Details**:
  ```javascript
  // Create a new file: src/services/assetDisposalService.js
  
  import api from './api';
  
  const assetDisposalService = {
    // Get all disposal requests
    getDisposalRequests: (params) => {
      return api.get('/assets/disposals/requests/', { params });
    },
    
    // Get a specific disposal request
    getDisposalRequest: (id) => {
      return api.get(`/assets/disposals/requests/${id}/`);
    },
    
    // Create a new disposal request
    createDisposalRequest: (data) => {
      return api.post('/assets/disposals/requests/', data);
    },
    
    // Update a disposal request
    updateDisposalRequest: (id, data) => {
      return api.put(`/assets/disposals/requests/${id}/`, data);
    },
    
    // Delete a disposal request
    deleteDisposalRequest: (id) => {
      return api.delete(`/assets/disposals/requests/${id}/`);
    },
    
    // Create a bulk disposal request
    createBulkDisposalRequest: (data) => {
      return api.post('/assets/disposals/bulk/', data);
    },
    
    // Get disposed assets
    getDisposedAssets: (params) => {
      return api.get('/assets/disposals/disposed/', { params });
    },
    
    // Upload disposal documents
    uploadDisposalDocuments: (id, formData) => {
      return api.post(`/assets/disposals/requests/${id}/documents/`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data'
        }
      });
    },
    
    // Get disposal documents
    getDisposalDocuments: (id) => {
      return api.get(`/assets/disposals/requests/${id}/documents/`);
    }
  };
  
  export default assetDisposalService;
  ```
- **Acceptance Criteria**:
  - The service should provide methods for all asset disposal operations
  - The service should handle API calls with proper error handling
  - The service should be consistent with other API services in the application
- **Dependencies**: None
- **Estimated Time**: 3 hours

#### Task F-ADS-05: Create Asset Disposal Redux Actions and Reducers
- **Task**: Implement Redux actions and reducers for asset disposal
- **Description**: Create actions and reducers to manage asset disposal state in the Redux store.
- **Implementation Details**:
  ```javascript
  // Create a new file: src/redux/actions/assetDisposalActions.js
  
  import assetDisposalService from '../../services/assetDisposalService';
  import { 
    DISPOSAL_REQUEST_LOADING, 
    DISPOSAL_REQUEST_SUCCESS, 
    DISPOSAL_REQUEST_ERROR,
    DISPOSAL_REQUESTS_LOADING,
    DISPOSAL_REQUESTS_SUCCESS,
    DISPOSAL_REQUESTS_ERROR,
    DISPOSED_ASSETS_LOADING,
    DISPOSED_ASSETS_SUCCESS,
    DISPOSED_ASSETS_ERROR,
    CREATE_DISPOSAL_REQUEST_SUCCESS,
    CREATE_DISPOSAL_REQUEST_ERROR,
    UPDATE_DISPOSAL_REQUEST_SUCCESS,
    UPDATE_DISPOSAL_REQUEST_ERROR
  } from '../types';
  
  // Get all disposal requests
  export const getDisposalRequests = (params) => async (dispatch) => {
    dispatch({ type: DISPOSAL_REQUESTS_LOADING });
    
    try {
      const response = await assetDisposalService.getDisposalRequests(params);
      dispatch({
        type: DISPOSAL_REQUESTS_SUCCESS,
        payload: response.data
      });
      return response.data;
    } catch (error) {
      dispatch({
        type: DISPOSAL_REQUESTS_ERROR,
        payload: error.response?.data || { message: error.message }
      });
      throw error;
    }
  };
  
  // Get a specific disposal request
  export const getDisposalRequest = (id) => async (dispatch) => {
    dispatch({ type: DISPOSAL_REQUEST_LOADING });
    
    try {
      const response = await assetDisposalService.getDisposalRequest(id);
      dispatch({
        type: DISPOSAL_REQUEST_SUCCESS,
        payload: response.data
      });
      return response.data;
    } catch (error) {
      dispatch({
        type: DISPOSAL_REQUEST_ERROR,
        payload: error.response?.data || { message: error.message }
      });
      throw error;
    }
  };
  
  // Create a new disposal request
  export const createDisposalRequest = (data) => async (dispatch) => {
    try {
      const response = await assetDisposalService.createDisposalRequest(data);
      dispatch({
        type: CREATE_DISPOSAL_REQUEST_SUCCESS,
        payload: response.data
      });
      return response.data;
    } catch (error) {
      dispatch({
        type: CREATE_DISPOSAL_REQUEST_ERROR,
        payload: error.response?.data || { message: error.message }
      });
      throw error;
    }
  };
  
  // Create a bulk disposal request
  export const createBulkDisposalRequest = (data) => async (dispatch) => {
    try {
      const response = await assetDisposalService.createBulkDisposalRequest(data);
      dispatch({
        type: CREATE_DISPOSAL_REQUEST_SUCCESS,
        payload: response.data
      });
      return response.data;
    } catch (error) {
      dispatch({
        type: CREATE_DISPOSAL_REQUEST_ERROR,
        payload: error.response?.data || { message: error.message }
      });
      throw error;
    }
  };
  
  // Get disposed assets
  export const getDisposedAssets = (params) => async (dispatch) => {
    dispatch({ type: DISPOSED_ASSETS_LOADING });
    
    try {
      const response = await assetDisposalService.getDisposedAssets(params);
      dispatch({
        type: DISPOSED_ASSETS_SUCCESS,
        payload: response.data
      });
      return response.data;
    } catch (error) {
      dispatch({
        type: DISPOSED_ASSETS_ERROR,
        payload: error.response?.data || { message: error.message }
      });
      throw error;
    }
  };
  
  // Update a disposal request
  export const updateDisposalRequest = (id, data) => async (dispatch) => {
    try {
      const response = await assetDisposalService.updateDisposalRequest(id, data);
      dispatch({
        type: UPDATE_DISPOSAL_REQUEST_SUCCESS,
        payload: response.data
      });
      return response.data;
    } catch (error) {
      dispatch({
        type: UPDATE_DISPOSAL_REQUEST_ERROR,
        payload: error.response?.data || { message: error.message }
      });
      throw error;
    }
  };
  
  // Delete a disposal request
  export const deleteDisposalRequest = (id) => async (dispatch) => {
    try {
      await assetDisposalService.deleteDisposalRequest(id);
      // Refresh the list after deletion
      dispatch(getDisposalRequests());
      return true;
    } catch (error) {
      // Handle error but don't dispatch an action
      throw error;
    }
  };
  
  // Create a new file: src/redux/reducers/assetDisposalReducer.js
  
  import {
    DISPOSAL_REQUEST_LOADING,
    DISPOSAL_REQUEST_SUCCESS,
    DISPOSAL_REQUEST_ERROR,
    DISPOSAL_REQUESTS_LOADING,
    DISPOSAL_REQUESTS_SUCCESS,
    DISPOSAL_REQUESTS_ERROR,
    DISPOSED_ASSETS_LOADING,
    DISPOSED_ASSETS_SUCCESS,
    DISPOSED_ASSETS_ERROR,
    CREATE_DISPOSAL_REQUEST_SUCCESS,
    CREATE_DISPOSAL_REQUEST_ERROR,
    UPDATE_DISPOSAL_REQUEST_SUCCESS,
    UPDATE_DISPOSAL_REQUEST_ERROR
  } from '../types';
  
  const initialState = {
    disposalRequests: {
      loading: false,
      data: [],
      error: null,
      pagination: {
        count: 0,
        next: null,
        previous: null
      }
    },
    disposalRequest: {
      loading: false,
      data: null,
      error: null
    },
    disposedAssets: {
      loading: false,
      data: [],
      error: null,
      pagination: {
        count: 0,
        next: null,
        previous: null
      }
    },
    createDisposalRequest: {
      error: null
    },
    updateDisposalRequest: {
      error: null
    }
  };
  
  const assetDisposalReducer = (state = initialState, action) => {
    switch (action.type) {
      case DISPOSAL_REQUESTS_LOADING:
        return {
          ...state,
          disposalRequests: {
            ...state.disposalRequests,
            loading: true,
            error: null
          }
        };
      
      case DISPOSAL_REQUESTS_SUCCESS:
        return {
          ...state,
          disposalRequests: {
            loading: false,
            data: action.payload.results || action.payload,
            error: null,
            pagination: {
              count: action.payload.count || 0,
              next: action.payload.next || null,
              previous: action.payload.previous || null
            }
          }
        };
      
      case DISPOSAL_REQUESTS_ERROR:
        return {
          ...state,
          disposalRequests: {
            ...state.disposalRequests,
            loading: false,
            error: action.payload
          }
        };
      
      case DISPOSAL_REQUEST_LOADING:
        return {
          ...state,
          disposalRequest: {
            ...state.disposalRequest,
            loading: true,
            error: null
          }
        };
      
      case DISPOSAL_REQUEST_SUCCESS:
        return {
          ...state,
          disposalRequest: {
            loading: false,
            data: action.payload,
            error: null
          }
        };
      
      case DISPOSAL_REQUEST_ERROR:
        return {
          ...state,
          disposalRequest: {
            ...state.disposalRequest,
            loading: false,
            error: action.payload
          }
        };
      
      case DISPOSED_ASSETS_LOADING:
        return {
          ...state,
          disposedAssets: {
            ...state.disposedAssets,
            loading: true,
            error: null
          }
        };
      
      case DISPOSED_ASSETS_SUCCESS:
        return {
          ...state,
          disposedAssets: {
            loading: false,
            data: action.payload.results || action.payload,
            error: null,
            pagination: {
              count: action.payload.count || 0,
              next: action.payload.next || null,
              previous: action.payload.previous || null
            }
          }
        };
      
      case DISPOSED_ASSETS_ERROR:
        return {
          ...state,
          disposedAssets: {
            ...state.disposedAssets,
            loading: false,
            error: action.payload
          }
        };
      
      case CREATE_DISPOSAL_REQUEST_SUCCESS:
        return {
          ...state,
          createDisposalRequest: {
            error: null
          }
        };
      
      case CREATE_DISPOSAL_REQUEST_ERROR:
        return {
          ...state,
          createDisposalRequest: {
            error: action.payload
          }
        };
      
      case UPDATE_DISPOSAL_REQUEST_SUCCESS:
        return {
          ...state,
          updateDisposalRequest: {
            error: null
          }
        };
      
      case UPDATE_DISPOSAL_REQUEST_ERROR:
        return {
          ...state,
          updateDisposalRequest: {
            error: action.payload
          }
        };
      
      default:
        return state;
    }
  };
  
  export default assetDisposalReducer;
  
  // Update src/redux/types.js to add the new action types
  
  // Asset Disposal Types
  export const DISPOSAL_REQUESTS_LOADING = 'DISPOSAL_REQUESTS_LOADING';
  export const DISPOSAL_REQUESTS_SUCCESS = 'DISPOSAL_REQUESTS_SUCCESS';
  export const DISPOSAL_REQUESTS_ERROR = 'DISPOSAL_REQUESTS_ERROR';
  
  export const DISPOSAL_REQUEST_LOADING = 'DISPOSAL_REQUEST_LOADING';
  export const DISPOSAL_REQUEST_SUCCESS = 'DISPOSAL_REQUEST_SUCCESS';
  export const DISPOSAL_REQUEST_ERROR = 'DISPOSAL_REQUEST_ERROR';
  
  export const DISPOSED_ASSETS_LOADING = 'DISPOSED_ASSETS_LOADING';
  export const DISPOSED_ASSETS_SUCCESS = 'DISPOSED_ASSETS_SUCCESS';
  export const DISPOSED_ASSETS_ERROR = 'DISPOSED_ASSETS_ERROR';
  
  export const CREATE_DISPOSAL_REQUEST_SUCCESS = 'CREATE_DISPOSAL_REQUEST_SUCCESS';
  export const CREATE_DISPOSAL_REQUEST_ERROR = 'CREATE_DISPOSAL_REQUEST_ERROR';
  
  export const UPDATE_DISPOSAL_REQUEST_SUCCESS = 'UPDATE_DISPOSAL_REQUEST_SUCCESS';
  export const UPDATE_DISPOSAL_REQUEST_ERROR = 'UPDATE_DISPOSAL_REQUEST_ERROR';
  
  // Update src/redux/rootReducer.js to include the new reducer
  
  import { combineReducers } from 'redux';
  import assetDisposalReducer from './reducers/assetDisposalReducer';
  
  const rootReducer = combineReducers({
    // Existing reducers...
    assetDisposal: assetDisposalReducer
  });
  
  export default rootReducer;
  ```
- **Acceptance Criteria**:
  - Redux actions should be implemented for all asset disposal operations
  - Redux reducers should handle all asset disposal state changes
  - The reducer should be integrated into the root reducer
  - Action types should be defined for all asset disposal operations
- **Dependencies**: F-ADS-04
- **Estimated Time**: 6 hours

### 2. Form Components

#### Task F-ADS-06: Create Asset Disposal Form Component
- **Task**: Implement a form component for creating asset disposal requests
- **Description**: Create a reusable form component for initiating asset disposals.
- **Implementation Details**:
  ```jsx
  // Create a new file: src/components/asset-disposal/AssetDisposalForm.js
  
  import React, { useState, useEffect } from 'react';
  import { useDispatch, useSelector } from 'react-redux';
  import { Form, Button, Row, Col, Card, Alert } from 'react-bootstrap';
  import { Formik, Field, ErrorMessage } from 'formik';
  import * as Yup from 'yup';
  import DatePicker from 'react-datepicker';
  import 'react-datepicker/dist/react-datepicker.css';
  import { createDisposalRequest } from '../../redux/actions/assetDisposalActions';
  import AssetSelector from '../common/AssetSelector';
  import FileUploader from '../common/FileUploader';
  import { toast } from 'react-toastify';
  
  const AssetDisposalForm = ({ onSuccess }) => {
    const dispatch = useDispatch();
    const [selectedAssets, setSelectedAssets] = useState([]);
    const [files, setFiles] = useState([]);
    const error = useSelector(state => state.assetDisposal.createDisposalRequest.error);
    
    const validationSchema = Yup.object().shape({
      reason: Yup.string().required('Reason is required'),
      disposal_date: Yup.date().required('Disposal date is required'),
      sold_value: Yup.number().nullable(),
      comments: Yup.string()
    });
    
    const initialValues = {
      reason: '',
      disposal_date: new Date(),
      sold_value: null,
      comments: ''
    };
    
    const handleSubmit = async (values, { setSubmitting, resetForm }) => {
      if (selectedAssets.length === 0) {
        toast.error('Please select at least one asset');
        setSubmitting(false);
        return;
      }
      
      try {
        const formData = {
          ...values,
          assets: selectedAssets.map(asset => asset.id)
        };
        
        const result = await dispatch(createDisposalRequest(formData));
        
        // Handle file uploads if there are any
        if (files.length > 0 && result.id) {
          const uploadFormData = new FormData();
          files.forEach(file => {
            uploadFormData.append('files', file);
          });
          
          await assetDisposalService.uploadDisposalDocuments(result.id, uploadFormData);
        }
        
        toast.success('Disposal request created successfully');
        resetForm();
        setSelectedAssets([]);
        setFiles([]);
        
        if (onSuccess) {
          onSuccess(result);
        }
      } catch (error) {
        toast.error('Failed to create disposal request');
      }
      
      setSubmitting(false);
    };
    
    const handleAssetSelect = (assets) => {
      setSelectedAssets(assets);
    };
    
    const handleFileChange = (uploadedFiles) => {
      setFiles(uploadedFiles);
    };
    
    return (
      <Card>
        <Card.Header>
          <Card.Title>Create Asset Disposal Request</Card.Title>
        </Card.Header>
        <Card.Body>
          {error && (
            <Alert variant="danger">
              {error.message || 'An error occurred while creating the disposal request'}
            </Alert>
          )}
          
          <Formik
            initialValues={initialValues}
            validationSchema={validationSchema}
            onSubmit={handleSubmit}
          >
            {({ handleSubmit, handleChange, values, touched, errors, isSubmitting, setFieldValue }) => (
              <Form onSubmit={handleSubmit}>
                <Row>
                  <Col md={12}>
                    <Form.Group className="mb-3">
                      <Form.Label>Select Assets</Form.Label>
                      <AssetSelector
                        selectedAssets={selectedAssets}
                        onAssetSelect={handleAssetSelect}
                      />
                      {selectedAssets.length === 0 && (
                        <div className="text-danger">Please select at least one asset</div>
                      )}
                    </Form.Group>
                  </Col>
                </Row>
                
                <Row>
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Reason</Form.Label>
                      <Form.Control
                        as="select"
                        name="reason"
                        value={values.reason}
                        onChange={handleChange}
                        isInvalid={touched.reason && !!errors.reason}
                      >
                        <option value="">Select a reason</option>
                        <option value="obsolete">Obsolete</option>
                        <option value="damaged">Damaged</option>
                        <option value="sold">Sold</option>
                        <option value="donated">Donated</option>
                        <option value="recycled">Recycled</option>
                        <option value="other">Other</option>
                      </Form.Control>
                      <Form.Control.Feedback type="invalid">
                        {errors.reason}
                      </Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                  
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Disposal Date</Form.Label>
                      <DatePicker
                        selected={values.disposal_date}
                        onChange={date => setFieldValue('disposal_date', date)}
                        className={`form-control ${touched.disposal_date && errors.disposal_date ? 'is-invalid' : ''}`}
                        dateFormat="yyyy-MM-dd"
                      />
                      {touched.disposal_date && errors.disposal_date && (
                        <div className="invalid-feedback d-block">
                          {errors.disposal_date}
                        </div>
                      )}
                    </Form.Group>
                  </Col>
                </Row>
                
                <Row>
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Sold Value</Form.Label>
                      <Form.Control
                        type="number"
                        name="sold_value"
                        value={values.sold_value || ''}
                        onChange={handleChange}
                        isInvalid={touched.sold_value && !!errors.sold_value}
                      />
                      <Form.Control.Feedback type="invalid">
                        {errors.sold_value}
                      </Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                </Row>
                
                <Row>
                  <Col md={12}>
                    <Form.Group className="mb-3">
                      <Form.Label>Comments</Form.Label>
                      <Form.Control
                        as="textarea"
                        rows={3}
                        name="comments"
                        value={values.comments}
                        onChange={handleChange}
                        isInvalid={touched.comments && !!errors.comments}
                      />
                      <Form.Control.Feedback type="invalid">
                        {errors.comments}
                      </Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                </Row>
                
                <Row>
                  <Col md={12}>
                    <Form.Group className="mb-3">
                      <Form.Label>Supporting Documents</Form.Label>
                      <FileUploader
                        files={files}
                        onChange={handleFileChange}
                        multiple
                        accept=".pdf,.doc,.docx,.jpg,.jpeg,.png"
                      />
                    </Form.Group>
                  </Col>
                </Row>
                
                <Button
                  variant="primary"
                  type="submit"
                  disabled={isSubmitting}
                >
                  {isSubmitting ? 'Submitting...' : 'Submit Disposal Request'}
                </Button>
              </Form>
            )}
          </Formik>
        </Card.Body>
      </Card>
    );
  };
  
  export default AssetDisposalForm;
  ```
- **Acceptance Criteria**:
  - The form should allow selection of assets for disposal
  - The form should include fields for reason, disposal date, sold value, and comments
  - The form should support document uploads
  - The form should validate user input
  - The form should submit data to the API and handle responses
- **Dependencies**: F-ADS-05
- **Estimated Time**: 6 hours

#### Task F-ADS-07: Create Bulk Asset Disposal Form Component
- **Task**: Implement a form component for creating bulk asset disposal requests
- **Description**: Create a form component for disposing of multiple assets at once.
- **Implementation Details**:
  ```jsx
  // Create a new file: src/components/asset-disposal/BulkAssetDisposalForm.js
  
  import React, { useState } from 'react';
  import { useDispatch, useSelector } from 'react-redux';
  import { Form, Button, Row, Col, Card, Alert, Table } from 'react-bootstrap';
  import { Formik } from 'formik';
  import * as Yup from 'yup';
  import DatePicker from 'react-datepicker';
  import 'react-datepicker/dist/react-datepicker.css';
  import { createBulkDisposalRequest } from '../../redux/actions/assetDisposalActions';
  import AssetSelector from '../common/AssetSelector';
  import FileUploader from '../common/FileUploader';
  import { toast } from 'react-toastify';
  
  const BulkAssetDisposalForm = ({ onSuccess }) => {
    const dispatch = useDispatch();
    const [selectedAssets, setSelectedAssets] = useState([]);
    const [files, setFiles] = useState([]);
    const error = useSelector(state => state.assetDisposal.createDisposalRequest.error);
    
    const validationSchema = Yup.object().shape({
      reason: Yup.string().required('Reason is required'),
      disposal_date: Yup.date().required('Disposal date is required'),
      comments: Yup.string(),
      individual_values: Yup.array().of(
        Yup.object().shape({
          asset_id: Yup.string().required(),
          sold_value: Yup.number().nullable()
        })
      )
    });
    
    const initialValues = {
      reason: '',
      disposal_date: new Date(),
      comments: '',
      individual_values: []
    };
    
    const handleSubmit = async (values, { setSubmitting, resetForm }) => {
      if (selectedAssets.length === 0) {
        toast.error('Please select at least one asset');
        setSubmitting(false);
        return;
      }
      
      try {
        // Prepare the form data
        const formData = {
          reason: values.reason,
          disposal_date: values.disposal_date,
          comments: values.comments,
          assets: selectedAssets.map(asset => asset.id),
          individual_values: values.individual_values
        };
        
        const result = await dispatch(createBulkDisposalRequest(formData));
        
        // Handle file uploads if there are any
        if (files.length > 0 && result.id) {
          const uploadFormData = new FormData();
          files.forEach(file => {
            uploadFormData.append('files', file);
          });
          
          await assetDisposalService.uploadDisposalDocuments(result.id, uploadFormData);
        }
        
        toast.success('Bulk disposal request created successfully');
        resetForm();
        setSelectedAssets([]);
        setFiles([]);
        
        if (onSuccess) {
          onSuccess(result);
        }
      } catch (error) {
        toast.error('Failed to create bulk disposal request');
      }
      
      setSubmitting(false);
    };
    
    const handleAssetSelect = (assets) => {
      setSelectedAssets(assets);
    };
    
    const handleFileChange = (uploadedFiles) => {
      setFiles(uploadedFiles);
    };
    
    return (
      <Card>
        <Card.Header>
          <Card.Title>Create Bulk Asset Disposal Request</Card.Title>
        </Card.Header>
        <Card.Body>
          {error && (
            <Alert variant="danger">
              {error.message || 'An error occurred while creating the bulk disposal request'}
            </Alert>
          )}
          
          <Formik
            initialValues={initialValues}
            validationSchema={validationSchema}
            onSubmit={handleSubmit}
            enableReinitialize
          >
            {({ handleSubmit, handleChange, values, touched, errors, isSubmitting, setFieldValue }) => {
              // Update individual_values when selectedAssets changes
              React.useEffect(() => {
                const newIndividualValues = selectedAssets.map(asset => ({
                  asset_id: asset.id,
                  sold_value: null
                }));
                setFieldValue('individual_values', newIndividualValues);
              }, [selectedAssets, setFieldValue]);
              
              return (
                <Form onSubmit={handleSubmit}>
                  <Row>
                    <Col md={12}>
                      <Form.Group className="mb-3">
                        <Form.Label>Select Assets</Form.Label>
                        <AssetSelector
                          selectedAssets={selectedAssets}
                          onAssetSelect={handleAssetSelect}
                          multiple
                        />
                        {selectedAssets.length === 0 && (
                          <div className="text-danger">Please select at least one asset</div>
                        )}
                      </Form.Group>
                    </Col>
                  </Row>
                  
                  <Row>
                    <Col md={6}>
                      <Form.Group className="mb-3">
                        <Form.Label>Reason</Form.Label>
                        <Form.Control
                          as="select"
                          name="reason"
                          value={values.reason}
                          onChange={handleChange}
                          isInvalid={touched.reason && !!errors.reason}
                        >
                          <option value="">Select a reason</option>
                          <option value="obsolete">Obsolete</option>
                          <option value="damaged">Damaged</option>
                          <option value="sold">Sold</option>
                          <option value="donated">Donated</option>
                          <option value="recycled">Recycled</option>
                          <option value="other">Other</option>
                        </Form.Control>
                        <Form.Control.Feedback type="invalid">
                          {errors.reason}
                        </Form.Control.Feedback>
                      </Form.Group>
                    </Col>
                    
                    <Col md={6}>
                      <Form.Group className="mb-3">
                        <Form.Label>Disposal Date</Form.Label>
                        <DatePicker
                          selected={values.disposal_date}
                          onChange={date => setFieldValue('disposal_date', date)}
                          className={`form-control ${touched.disposal_date && errors.disposal_date ? 'is-invalid' : ''}`}
                          dateFormat="yyyy-MM-dd"
                        />
                        {touched.disposal_date && errors.disposal_date && (
                          <div className="invalid-feedback d-block">
                            {errors.disposal_date}
                          </div>
                        )}
                      </Form.Group>
                    </Col>
                  </Row>
                  
                  {selectedAssets.length > 0 && (
                    <Row>
                      <Col md={12}>
                        <Form.Group className="mb-3">
                          <Form.Label>Individual Asset Values</Form.Label>
                          <Table striped bordered hover>
                            <thead>
                              <tr>
                                <th>Asset</th>
                                <th>Sold Value</th>
                              </tr>
                            </thead>
                            <tbody>
                              {values.individual_values.map((item, index) => {
                                const asset = selectedAssets.find(a => a.id === item.asset_id);
                                return (
                                  <tr key={item.asset_id}>
                                    <td>{asset ? `${asset.name} (${asset.asset_code})` : item.asset_id}</td>
                                    <td>
                                      <Form.Control
                                        type="number"
                                        name={`individual_values[${index}].sold_value`}
                                        value={item.sold_value || ''}
                                        onChange={handleChange}
                                      />
                                    </td>
                                  </tr>
                                );
                              })}
                            </tbody>
                          </Table>
                        </Form.Group>
                      </Col>
                    </Row>
                  )}
                  
                  <Row>
                    <Col md={12}>
                      <Form.Group className="mb-3">
                        <Form.Label>Comments</Form.Label>
                        <Form.Control
                          as="textarea"
                          rows={3}
                          name="comments"
                          value={values.comments}
                          onChange={handleChange}
                          isInvalid={touched.comments && !!errors.comments}
                        />
                        <Form.Control.Feedback type="invalid">
                          {errors.comments}
                        </Form.Control.Feedback>
                      </Form.Group>
                    </Col>
                  </Row>
                  
                  <Row>
                    <Col md={12}>
                      <Form.Group className="mb-3">
                        <Form.Label>Supporting Documents</Form.Label>
                        <FileUploader
                          files={files}
                          onChange={handleFileChange}
                          multiple
                          accept=".pdf,.doc,.docx,.jpg,.jpeg,.png"
                        />
                      </Form.Group>
                    </Col>
                  </Row>
                  
                  <Button
                    variant="primary"
                    type="submit"
                    disabled={isSubmitting}
                  >
                    {isSubmitting ? 'Submitting...' : 'Submit Bulk Disposal Request'}
                  </Button>
                </Form>
              );
            }}
          </Formik>
        </Card.Body>
      </Card>
    );
  };
  
  export default BulkAssetDisposalForm;
  ```
- **Acceptance Criteria**:
  - The form should allow selection of multiple assets for disposal
  - The form should include common fields for all assets (reason, disposal date, comments)
  - The form should allow individual sold values for each asset
  - The form should support document uploads
  - The form should validate user input
  - The form should submit data to the API and handle responses
- **Dependencies**: F-ADS-05
- **Estimated Time**: 6 hours