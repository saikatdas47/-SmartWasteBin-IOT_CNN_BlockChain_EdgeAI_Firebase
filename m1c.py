from pyfingerprint.pyfingerprint import PyFingerprint

def init_fingerprint():
    try:
        f = PyFingerprint('/dev/serial0', 57600, 0xFFFFFFFF, 0x00000000)
        if not f.verifyPassword():
            raise ValueError('Fingerprint sensor password wrong.')
    except Exception as e:
        print('Failed to initialize fingerprint sensor:', e)
        exit(1)
    return f

if __name__ == "__main__":
    f = init_fingerprint()
    print("Clearing all fingerprints from database...")
    f.clearDatabase()
    print("All fingerprints have been deleted.")
