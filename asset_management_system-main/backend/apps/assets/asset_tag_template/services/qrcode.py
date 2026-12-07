from io import BytesIO


class QRCodeGenerator:

    @staticmethod
    def generate(value: str) -> BytesIO:
        import qrcode

        qr = qrcode.QRCode(
            version=1,
            box_size=8,
            border=2,
        )

        qr.add_data(value)

        qr.make(fit=True)

        image = qr.make_image(
            fill_color="black",
            back_color="white",
        )

        output = BytesIO()

        image.save(output, format="PNG")

        output.seek(0)

        return output