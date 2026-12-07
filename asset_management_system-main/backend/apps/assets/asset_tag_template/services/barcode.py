from io import BytesIO


class BarcodeGenerator:

    @staticmethod
    def generate(value: str) -> BytesIO:
        import barcode
        from barcode.writer import ImageWriter

        output = BytesIO()

        barcode_class = barcode.get_barcode_class("code128")

        barcode_instance = barcode_class(
            value,
            writer=ImageWriter()
        )

        barcode_instance.write(
            output,
            options={
                "write_text": False,
                "module_width": 0.25,
                "module_height": 15,
                "quiet_zone": 1,
            },
        )

        output.seek(0)

        return output