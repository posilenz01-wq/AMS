import React from 'react';
import { QRCodeSVG } from 'qrcode.react';
import { Box, BoxProps } from '@mui/material';

export interface QRCodeProps extends Omit<BoxProps, 'children'> {
  /**
   * The value to encode in the QR code
   */
  value: string;
  /**
   * The size of the QR code (defaults to 128)
   */
  size?: number;
  /**
   * The background color of the QR code (defaults to '#ffffff')
   */
  bgColor?: string;
  /**
   * The foreground color of the QR code (defaults to '#000000')
   */
  fgColor?: string;
  /**
   * The level of error correction (defaults to 'L')
   * L - Low (7% of codewords can be restored)
   * M - Medium (15% of codewords can be restored)
   * Q - Quartile (25% of codewords can be restored)
   * H - High (30% of codewords can be restored)
   */
  level?: 'L' | 'M' | 'Q' | 'H';
  /**
   * Include a margin around the QR code (defaults to true)
   */
  includeMargin?: boolean;
  /**
   * URL for the image to be shown in the center of the QR code
   */
  imageSettings?: {
    src: string;
    height: number;
    width: number;
    excavate?: boolean;
  } | undefined;
}

/**
 * QRCode component for generating QR codes
 */
const QRCode: React.FC<QRCodeProps> = ({
  value,
  size = 128,
  bgColor = '#ffffff',
  fgColor = '#000000',
  level = 'L',
  imageSettings,
  ...boxProps
}) => {
  return (
    <Box {...boxProps}>
      <QRCodeSVG
        value={value}
        size={size}
        bgColor={bgColor}
        fgColor={fgColor}
        level={level}
        imageSettings={
          imageSettings
            ? { ...imageSettings, excavate: imageSettings.excavate ?? false }
            : undefined
        }
      />
    </Box>
  );
};

export default QRCode;