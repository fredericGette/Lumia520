# Configuration of a Lumia 520 for development

> [!NOTE]
> Nothing indicated here is mandatory. This is just an example of configuration.  

## Unlock and root the phone

Use [wpi](https://github.com/fredericGette/wpi) to unlock and root the phone.  

```
wpi --ffu=C:\Users\frede\Lumia520\Denim_RM914_059S341_3058.51000.1523.1010\RM914_3058.51000.1523.1010_RETAIL_apac_australia_new_zealand_295_10_482764_prd_signed.ffu --hex=C:\Users\frede\Lumia520\Emergency\FAST8930_FAME_ROW.hex --sbl3Bin=C:\Users\frede\Lumia520\Engineering-SBL3s\Engineering-SBL3-Lumia-520.bin --donorFfu=C:\Users\frede\supported-ffu\RM1085_1078.0053.10586.13169.13829.034EA6_retail_prod_signed.ffu --uefiBsNvBin=E:\wpi\UEFI_BS_NV.bin
```

> [!WARNING]
> The first boot after the unlock and root procedure can be pretty long.  


## First configuration

During the *Out Of the Box Experience* (OOBE), configure the phone as below:  
- Language = English (United-States)
- Accept the *Terms of Use*.
- Connect to Wi-Fi.
- Accept *Wi-Fi Sense* default configuration.
- Choose *recommended* phone settings.
- Accept *Time and region* default configuration.
- Select *Sign in later* in the *Keep your life in sync* page.
- Deselect *Join the Nokia Improvement Program* in the *Thank you for choosing Nokia* page.


## Install apps

Use the _Windows Phone Application Deployment_ tool installed along Visual Studio to install the following apps:  

- [WPTweaker](https://github.com/sensboston/WPTweaker)
- [CMD.Injector_WP8](https://github.com/fadilfadz01/CMD.Injector_WP8)
- [wp81MyInfo](https://github.com/fredericGette/wp81MyInfo)
- [wp81Sshd](https://github.com/fredericGette/wp81Sshd)

## Second configuration

In CMD.Injector_WP8:  
- Reboot the phone as asked to intialize the app.
- Select *Home* then *Inject*, then reboot.
- Select *BootConfig* and switch on *TestSigning* and *NonIntegrityChecks* in *Boot Loader*, then reboot.

In WPTweaker:  
- In *System*, activate *'Never' screen timeout option*.
- In *System*, select *Never* value for *Screen timeout (on battery)*.
- In *System*, select *Never* value for *Screen timeout (when charging)*.
- Quit the app and reboot the phone.

With wp81MyInfo:  
- Pin to start the application and use a wide tile to see the current Wifi IP and Bluetooth addresses of the phone.  

With wp81Sshd:  
- Follow the installation and deployment instructions noted in the repository's README.

## Suppress the SIM error dialog

Without a SIM card, the phone displays this dialog at boot, above the other applications, until *close* is tapped:  

![SIM error](sim_error.png)

To suppress it (see [Windows registry](../windows_registry/README.md)), run this command (in an SSH session for example), then reboot the phone:  

```
reg add HKLM\Software\Microsoft\Phone\Test /v SuppressInvalidSimDialog /t REG_DWORD /d 1 /f
```
