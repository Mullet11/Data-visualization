def number(value, decimals=0):
    if value is None:
        return '–'
    return f'{value:,.{decimals}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def signed(value, decimals=0):
    if value is None:
        return '–'
    return ('+' if value > 0 else '') + number(value, decimals)
