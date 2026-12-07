import React from 'react';
import ReactBarcode from 'react-barcode';
import { Box, BoxProps } from '@mui/material';

export interface BarcodeProps extends Omit<BoxProps, 'children'> {
  /**
   * The value to encode in the barcode
   */
  value: string;
  /**
   * The width of a single bar (defaults to 2)
   */
  width?: number;
  /**
   * The height of the barcode (defaults to 100)
   */
  height?: number;
  /**
   * The format of the barcode (defaults to 'CODE128')
   */
  format?: 'CODE128' | 'CODE128A' | 'CODE128B' | 'CODE128C' | 'EAN13' | 'EAN8' | 'UPC' | 'CODE39' | 'ITF14' | 'MSI' | 'pharmacode';
  /**
   * Display value text under the barcode (defaults to true)
   */
  displayValue?: boolean;
  /**
   * Font size of the value text (defaults to 20)
   */
  fontSize?: number;
  /**
   * Text alignment of the value text (defaults to 'center')
   */
  textAlign?: 'left' | 'center' | 'right';
  /**
   * Text position of the value text (defaults to 'bottom')
   */
  textPosition?: 'top' | 'bottom';
  /**
   * Text margin of the value text (defaults to 2)
   */
  textMargin?: number;
  /**
   * Background color of the barcode (defaults to '#ffffff')
   */
  background?: string;
  /**
   * Line color of the barcode (defaults to '#000000')
   */
  lineColor?: string;
  /**
   * Margin around the barcode (defaults to 10)
   */
  margin?: number;
  /**
   * Whether to add a quiet zone to the barcode (defaults to true)
   */
  marginTop?: number;
  /**
   * Whether to add a quiet zone to the barcode (defaults to true)
   */
  marginBottom?: number;
  /**
   * Whether to add a quiet zone to the barcode (defaults to true)
   */
  marginLeft?: number;
  /**
   * Whether to add a quiet zone to the barcode (defaults to true)
   */
  marginRight?: number;
}

/**
 * Barcode component for generating various types of barcodes
 */
const Barcode: React.FC<BarcodeProps> = ({
  value,
  width = 2,
  height = 100,
  format = 'CODE128',
  displayValue = true,
  fontSize = 20,
  textAlign = 'center',
  textPosition = 'bottom',
  textMargin = 2,
  background = '#ffffff',
  lineColor = '#000000',
  margin = 10,
  marginTop,
  marginBottom,
  marginLeft,
  marginRight,
  ...boxProps
}) => {
  return (
    <Box {...boxProps}>
      <ReactBarcode
        value={value}
        width={width}
        height={height}
        format={format}
        displayValue={displayValue}
        fontSize={fontSize}
        textAlign={textAlign}
        textPosition={textPosition}
        textMargin={textMargin}
        background={background}
        lineColor={lineColor}
        margin={margin}
        marginTop={marginTop}
        marginBottom={marginBottom}
        marginLeft={marginLeft}
        marginRight={marginRight}
      />
    </Box>
  );
};

export default Barcode;