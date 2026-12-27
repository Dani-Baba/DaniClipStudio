
DANICLIP STUDIO
========================================

LOCAL VIDEO AUTOMATION SOFTWARE
Windows 10 / Windows 11 (64-bit)


1. FIRST-TIME INSTALLATION
----------------------------------------
1. Open the DaniClip Studio folder.
2. Double-click setup.bat.
3. Setup will download and install the
   required software and dependencies.
4. Wait until installation finishes.
5. A DaniClip Studio shortcut will be
   created on your Windows Desktop.


2. STARTING THE APPLICATION
----------------------------------------
Recommended method:

1. Double-click DaniClip Studio on your Desktop.
2. DaniClip Studio backend will start.
3. Your default browser will open automatically.
4. The application will appear in your browser.

Alternative launch method:

Open the application folder and run:

scripts\start.bat

Application address:

http://127.0.0.1:8000


3. INSTALLATION REQUIREMENTS
----------------------------------------
- Windows 10 or Windows 11 (64-bit)
- Active internet connection during setup
- Windows Package Manager (winget)
- Microsoft App Installer

Setup installs/configures:

- Python 3.11
- FFmpeg and FFprobe
- Node.js and npm
- Python backend dependencies
- Frontend dependencies
- Frontend production build
- Required speech recognition model


4. DATA STORAGE
----------------------------------------
Application data is stored locally in:

DaniClip-Data\

This folder contains:

- Projects
- Database
- AI Models
- Exports
- Backups
- Application logs


5. IMPORTANT DATA SAFETY
----------------------------------------
IMPORTANT:

Do not delete DaniClip-Data when updating
or reinstalling DaniClip Studio.

Your existing database, projects, videos,
models, exports and backups are stored here.

The installer is designed to preserve
this folder during installation and updates.


6. DATABASE
----------------------------------------
The database is initialized automatically
when the backend starts for the first time.

Database migrations are handled during
application startup.


7. LOCAL ACCESS AND PRIVACY
----------------------------------------
DaniClip Studio runs locally on your computer.

Application address:

http://127.0.0.1:8000


8. SUPPORT
----------------------------------------
DaniClip Studio

Developed by M.Danish AI Automation & Software Engineer.
