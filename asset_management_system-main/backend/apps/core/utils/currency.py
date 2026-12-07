import sys
from babel import Locale
from babel.numbers import get_currency_name, get_currency_symbol

def get_all_currencies(locale_identifier='en_US'):
    """
    Retrieves a list of currency data (code, name, symbol) recognized by Babel
    for a specified locale.

    Args:
        locale_identifier (str): The locale to use for naming and symbol
                                 conventions (e.g., 'en_US', 'de_DE').
                                 Defaults to 'en_US'.

    Returns:
        list[dict]: A list of currency arrays, where each inner array is
                    [currency_code, currency_name, currency_symbol].
                    Returns an empty list on error.
    """
    currency_data = []

    # 1. Parse the locale identifier to get the Locale object
    locale_obj = Locale.parse(locale_identifier)

    # 2. Get all known currency codes for that locale
    # locale_obj.currencies is a mapping of codes to localized names.
    currency_codes = sorted(locale_obj.currencies.keys())

    # 3. Iterate through codes and retrieve detailed info
    for code in currency_codes:
        # Skip codes that are often historical or meta-currencies if the
        # symbol cannot be easily retrieved (optional filtering)
        if len(code) != 3:
                continue

        # Retrieve name and symbol using the specified locale
        name = get_currency_name(code, locale=locale_identifier)
        symbol = get_currency_symbol(code, locale=locale_identifier)

        # Append the structured data to the list
        currency_data.append({
            'code': code,
            'name': name,
            'symbol': symbol
        })

    return currency_data
