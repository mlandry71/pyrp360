
"""Android USB host serial port.

This project uses the CDC-ACM driver for the DigiTech RP360.
"""

from usb4a import usb
from .cdcacmserial4a import CdcAcmSerial


def get_serial_port(device_name, *args, **kwargs):
    """Return a CDC-ACM serial connection for the named USB device."""
    device = usb.get_usb_device(device_name)

    if not device:
        raise usb.USBError("Device does not exist!")

    return CdcAcmSerial(device_name, *args, **kwargs)
