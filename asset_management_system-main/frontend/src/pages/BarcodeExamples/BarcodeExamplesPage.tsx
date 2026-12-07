import React, { useState } from 'react';
import {
  Box,
  Typography,
  Paper,
  TextField,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Slider,
  FormControlLabel,
  Switch,
  Divider,
  Card,
  CardContent,
  CardHeader,
} from '@mui/material';
import { Barcode, QRCode } from '../../components/barcodes';

const BarcodeExamplesPage: React.FC = () => {
  // Barcode state
  const [barcodeValue, setBarcodeValue] = useState('1234567890128');
  const [barcodeFormat, setBarcodeFormat] = useState<
    'CODE128' | 'EAN13' | 'CODE39'
  >('CODE128');
  const [barcodeWidth, setBarcodeWidth] = useState(2);
  const [barcodeHeight, setBarcodeHeight] = useState(60);
  const [barcodeDisplayValue, setBarcodeDisplayValue] = useState(true);

  // QR Code state
  const [qrValue, setQrValue] = useState('https://example.com');
  const [qrSize, setQrSize] = useState(168);
  const [qrLevel, setQrLevel] = useState<'L' | 'M' | 'Q' | 'H'>('M');
  const [qrIncludeMargin, setQrIncludeMargin] = useState(true);

  // Asset example state
  const [assetId, setAssetId] = useState('AST-2023-001');
  const [assetName, setAssetName] = useState('Dell Latitude 7420');
  const [assetUrl, setAssetUrl] = useState(
    'https://asset.example.com/AST-2023-001'
  );

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">Barcode & QR Code Examples</h3>

      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">
            <Typography variant="body1">
              This page demonstrates how to use the Barcode and QR Code
              components in your application.
            </Typography>
          </div>
        </div>

        <div className="gridWrapper">
          {/* Barcode and QR Code Examples */}
          <Box
            sx={{
              display: 'flex',
              flexDirection: { xs: 'column', md: 'row' },
              gap: 4,
              mb: 4,
            }}
          >
            {/* Barcode Examples */}
            <Box sx={{ flex: 1 }}>
              <Card elevation={2}>
                <CardHeader title="Barcode Examples" />
                <CardContent>
                  <Box mb={3}>
                    <TextField
                      fullWidth
                      label="Barcode Value"
                      value={barcodeValue}
                      onChange={(e) => setBarcodeValue(e.target.value)}
                      margin="normal"
                    />

                    <FormControl fullWidth margin="normal">
                      <InputLabel>Barcode Format</InputLabel>
                      <Select
                        value={barcodeFormat}
                        onChange={(e) =>
                          setBarcodeFormat(
                            e.target.value as 'CODE128' | 'EAN13' | 'CODE39'
                          )
                        }
                        label="Barcode Format"
                      >
                        <MenuItem value="CODE128">CODE128</MenuItem>
                        <MenuItem value="EAN13">EAN13</MenuItem>
                        <MenuItem value="CODE39">CODE39</MenuItem>
                      </Select>
                    </FormControl>

                    <Typography gutterBottom>Width: {barcodeWidth}</Typography>
                    <Slider
                      value={barcodeWidth}
                      onChange={(_, value) => setBarcodeWidth(value as number)}
                      min={1}
                      max={4}
                      step={0.5}
                      marks
                      valueLabelDisplay="auto"
                    />

                    <Typography gutterBottom>
                      Height: {barcodeHeight}
                    </Typography>
                    <Slider
                      value={barcodeHeight}
                      onChange={(_, value) => setBarcodeHeight(value as number)}
                      min={50}
                      max={200}
                      step={10}
                      marks
                      valueLabelDisplay="auto"
                    />

                    <FormControlLabel
                      control={
                        <Switch
                          checked={barcodeDisplayValue}
                          onChange={(e) =>
                            setBarcodeDisplayValue(e.target.checked)
                          }
                        />
                      }
                      label="Display Value"
                    />
                  </Box>

                  <Paper
                    elevation={1}
                    sx={{ p: 2, display: 'flex', justifyContent: 'center' }}
                  >
                    <Barcode
                      value={barcodeValue}
                      format={barcodeFormat}
                      width={barcodeWidth}
                      height={barcodeHeight}
                      displayValue={barcodeDisplayValue}
                    />
                  </Paper>
                </CardContent>
              </Card>
            </Box>

            {/* QR Code Examples */}
            <Box sx={{ flex: 1 }}>
              <Card elevation={2}>
                <CardHeader title="QR Code Examples" />
                <CardContent>
                  <Box mb={3}>
                    <TextField
                      fullWidth
                      label="QR Code Value"
                      value={qrValue}
                      onChange={(e) => setQrValue(e.target.value)}
                      margin="normal"
                    />

                    <Typography gutterBottom>Size: {qrSize}px</Typography>
                    <Slider
                      value={qrSize}
                      onChange={(_, value) => setQrSize(value as number)}
                      min={64}
                      max={256}
                      step={8}
                      marks
                      valueLabelDisplay="auto"
                    />

                    <FormControl fullWidth margin="normal">
                      <InputLabel>Error Correction Level</InputLabel>
                      <Select
                        value={qrLevel}
                        onChange={(e) =>
                          setQrLevel(e.target.value as 'L' | 'M' | 'Q' | 'H')
                        }
                        label="Error Correction Level"
                      >
                        <MenuItem value="L">Low (7%)</MenuItem>
                        <MenuItem value="M">Medium (15%)</MenuItem>
                        <MenuItem value="Q">Quartile (25%)</MenuItem>
                        <MenuItem value="H">High (30%)</MenuItem>
                      </Select>
                    </FormControl>

                    <FormControlLabel
                      control={
                        <Switch
                          checked={qrIncludeMargin}
                          onChange={(e) => setQrIncludeMargin(e.target.checked)}
                        />
                      }
                      label="Include Margin"
                    />
                  </Box>

                  <Paper
                    elevation={1}
                    sx={{ p: 2, display: 'flex', justifyContent: 'center' }}
                  >
                    <QRCode
                      value={qrValue}
                      size={qrSize}
                      level={qrLevel}
                      includeMargin={qrIncludeMargin}
                    />
                  </Paper>
                </CardContent>
              </Card>
            </Box>
          </Box>

          {/* Asset Tagging Example */}
          <Card elevation={2}>
            <CardHeader title="Asset Tagging Example" />
            <CardContent>
              <Typography variant="body1" paragraph>
                This example shows how you might use barcodes and QR codes for
                asset tagging in your application.
              </Typography>

              <Box
                sx={{
                  display: 'flex',
                  flexDirection: { xs: 'column', md: 'row' },
                  gap: 3,
                }}
              >
                <Box sx={{ flex: { xs: '1', md: '0 0 33%' } }}>
                  <TextField
                    fullWidth
                    label="Asset Tag"
                    value={assetId}
                    onChange={(e) => setAssetId(e.target.value)}
                    margin="normal"
                  />
                  <TextField
                    fullWidth
                    label="Asset Name"
                    value={assetName}
                    onChange={(e) => setAssetName(e.target.value)}
                    margin="normal"
                  />
                  <TextField
                    fullWidth
                    label="Asset URL"
                    value={assetUrl}
                    onChange={(e) => setAssetUrl(e.target.value)}
                    margin="normal"
                  />
                </Box>

                <Box sx={{ flex: { xs: '1', md: '0 0 67%' } }}>
                  <Paper
                    elevation={3}
                    sx={{
                      p: 3,
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      gap: 2,
                      border: '1px dashed #ccc',
                    }}
                  >
                    <Typography variant="h6">{assetName}</Typography>
                    <Typography variant="body2" color="text.secondary">
                      Asset Tag: {assetId}
                    </Typography>

                    <Box
                      display="flex"
                      justifyContent="space-around"
                      width="100%"
                      mt={2}
                    >
                      <Box textAlign="center">
                        <Typography variant="subtitle2" gutterBottom>
                          Barcode
                        </Typography>
                        <Barcode
                          value={assetId}
                          height={60}
                          displayValue={false}
                          margin={0}
                        />
                      </Box>

                      <Divider orientation="vertical" flexItem />

                      <Box textAlign="center">
                        <Typography variant="subtitle2" gutterBottom>
                          QR Code
                        </Typography>
                        <QRCode value={assetUrl} size={100} />
                      </Box>
                    </Box>

                    <Typography variant="caption" sx={{ mt: 2 }}>
                      Scan QR code for detailed asset information
                    </Typography>
                  </Paper>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default BarcodeExamplesPage;
