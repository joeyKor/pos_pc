def simple_decrypt(encrypted_string):
    decrypted_string = ""
    for char in encrypted_string:
        if char.isdigit():
            decrypted_digit = (int(char) - 3 + 10) % 10
            decrypted_string += str(decrypted_digit)
        else:
            # Handle other characters if necessary
            decrypted_string += char
    
    # Add hyphens for formatting
    if len(decrypted_string) > 11:
        decrypted_string = decrypted_string[:3] + '-' + decrypted_string[3:7] + '-' + decrypted_string[7:11] + '-' + decrypted_string[11:]
    elif len(decrypted_string) > 7:
        decrypted_string = decrypted_string[:3] + '-' + decrypted_string[3:7] + '-' + decrypted_string[7:]
    elif len(decrypted_string) > 3:
        decrypted_string = decrypted_string[:3] + '-' + decrypted_string[3:]

    return decrypted_string

# Example usage:
# Replace with the actual encrypted string from the QR code
encrypted_string_from_qr = '321321321'
decrypted_account_number = simple_decrypt(encrypted_string_from_qr)
print(f"Decrypted Account Number: {decrypted_account_number}")