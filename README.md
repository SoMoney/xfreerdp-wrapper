# **ZRDP: A XFreeRDP GUI Wrapper written in python. Compatable with FIPS Environments**

## **Product Summary**
ZRDP is an XFreeRDP Wrapper written in python to offer users a graphical user interface (GUI) for managing multiple RDP (Remote Desktop Protocol) connectionsi, and includes support for **FIPS** and **SmartCard/Yubikey authentication**.

### **Key Features**
- **GUI Design**:
  - Customizable profiles (Color, Compact, Standard, Spacious).

- **Smartcard / Yubikey Management**:
  - Full support for **FIPS 140-2**
  - Automatic detection of smartcards and readers.
  - Dropdown for selecting smartcards with detailed reader information.
  - Refresh functionality for real-time updates.

- **Connection Management**:
  - Save, load, and manage multiple RDP profiles.
  - Support for custom resolutions, color depths, and fullscreen mode.
  - Session timeout configuration for idle connections.
  - Active connection monitoring with the ability to disconnect individual or all sessions.

- **FIPS Configuration Guide**:
  - Built-in notes section for configuring Kerberos and RDP servers in FIPS-compliant environments using windows.

---

## **XFREERDP Build Prerequisites**

To build and run ZRDP fully, you need to compile **XFreeRDP 3.16+** into **/usr/local** with the following **CMake configuration options**:

```bash
cmake -DCMAKE_BUILD_TYPE=RelWithDebInfo \
    -DWITH_GSSAPI=ON \
    -DWITH_OPENSSL=ON \
    -DWITH_FIPS=ON \
    -DWITH_X11=ON \
    -DWITH_PULSE=ON \
    -DWITH_CUPS=ON \
    -DWITH_CHANNELS=ON \
    -DWITH_CLIENT=ON \
    -DWITH_SERVER=OFF \
    -DWITH_ALSA=OFF \
    -DWITH_FFMPEG=OFF \
    -DWITH_PKCS11=ON \
    -DWITH_INTERNAL_MD4=OFF \
    -DWITH_INTERNAL_MD5=OFF \
    -DWITH_INTERNAL_RC4=OFF \
    -DWITH_CLIENT_WAYLAND=OFF \
    -DWITH_PCSC=ON \
    -DWITH_SDL3=OFF ..
```

### **Required Libraries and Tools**
Ensure the following dependencies are installed on your system before building **XFreeRDP**:
- **Core Libraries**:
  - `libssl-dev` (OpenSSL)
  - `libgssapi-krb5-dev` (GSSAPI/Kerberos)
  - `libpcsclite-dev` (PC/SC for smartcard support)
  - `libx11-dev` (X11 support)
  - `libpulse-dev` (PulseAudio)
  - `libcups2-dev` (CUPS for printing)

- **Optional Libraries**:
  - `libwayland-dev` (Wayland support, if needed)
  - `libsdl2-dev` (SDL2, if needed)

- **Build Tools**:
  - `cmake` (3.16 or higher)
  - `gcc` or `clang` (C/C++ compiler)
  - `make` or `ninja` (build system)

---

## **Usage**

1. **Run the Wrapper**:
   ```bash
   python3 zrdp.py
   ```

2. **Configure Your RDP Connection**:
   - Select a saved profile or create a new one.
   - Configure server, credentials, and security settings.
   - Choose a smartcard for authentication (if required).

3. **Connect to the RDP Server**:
   - Click the **Connect** button to establish a session.
   - Monitor active connections and disconnect as needed.

---

## **System Requirements**

- **Operating System**: Linux or Unix-like systems with X11.
- **Python Version**: Python 3.8 or higher.
- **XFreeRDP Version**: 3.16 or higher (compiled with the required options).

## **Known Issues**

- Modular Mode is Broken (and disabled)
- Themes can be saved application may need a restart to see it.
- Xfreerdp must be installed into /usr/local/bin/xfreerdp by default but in the Prefrences you could try pointint to your own xfreeinstall location. 

