; SPDX-License-Identifier: AGPL-3.0-or-later
; Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
; Inno Setup script of the OGR FEM2D installer (spec 032, calqued on OGR Data's spec 044). Run it through
; packaging/build.py, which passes the version and the folders:
;   ISCC /DAppVersion=0.1.1 /DSourceDir=<staged program folder>
;        /DOutputDir=<build\release> /DOutputName=<file name without .exe>
;        /DIconFile=<ogr-fem2d.ico> /DWizardImages=<bmp,…> /DWizardSmallImages=<bmp,…>
;        ogr-fem2d.iss
; The staged folder holds the frozen program, LICENSE.txt,
; THIRD-PARTY-NOTICES.md and README.txt (build.py stage()).

#ifndef AppVersion
  #error AppVersion is not defined: run packaging/build.py
#endif
#ifndef SourceDir
  #error SourceDir is not defined: run packaging/build.py
#endif
#ifndef OutputDir
  #error OutputDir is not defined: run packaging/build.py
#endif
#ifndef OutputName
  #error OutputName is not defined: run packaging/build.py
#endif
#ifndef IconFile
  #error IconFile is not defined: run packaging/build.py
#endif
#ifndef WizardImages
  #error WizardImages is not defined: run packaging/build.py
#endif
#ifndef WizardSmallImages
  #error WizardSmallImages is not defined: run packaging/build.py
#endif

#define AppName "OGR FEM2D"
#define ExeName "OGR FEM2D.exe"
; Never change it: it is how a new version finds the installed one (RF-11).
#define AppGuid "8D3C7E41-29A4-49AB-923C-624C1B823A1A"
#define ProgId "OGRFEM2D.Project"

[Setup]
AppId={{{#AppGuid}}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Samuel Sáez López (UPCT)
AppPublisherURL=https://opengeorock.org
AppSupportURL=https://github.com/samuelsl27/OGR-FEM2D/issues
AppUpdatesURL=https://github.com/samuelsl27/OGR-FEM2D/releases
AppCopyright=© 2026 Samuel Sáez López — AGPL-3.0-or-later
VersionInfoVersion={#AppVersion}
UninstallDisplayName={#AppName}
UninstallDisplayIcon={app}\{#ExeName}
; spec 032: the wizard asks "all users" (asks for elevation) or "only me"
; (does not); a silent install is for all users unless /CURRENTUSER (RF-14).
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog commandline
DefaultDirName={autopf}\{#AppName}
DisableProgramGroupPage=yes
; spec 032: Windows' interface language picks the wizard's, English by default
ShowLanguageDialog=no
LanguageDetectionMethod=uilanguage
; spec 032: the AGPL in the wizard
LicenseFile={#SourceDir}\LICENSE.txt
ChangesAssociations=yes
CloseApplications=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
WizardStyle=modern
SetupIconFile={#IconFile}
; spec 032 RF-3: the OGR FEM2D icon in the wizard, one file per screen scale (Inno picks it)
WizardImageFile={#WizardImages}
WizardSmallImageFile={#WizardSmallImages}
OutputDir={#OutputDir}
OutputBaseFilename={#OutputName}
Compression=lzma2/max
SolidCompression=yes

; English first: it is the language when Windows' is neither of the two (RF-4)
[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[CustomMessages]
en.ProjectFileType=OGR FEM2D project
es.ProjectFileType=Proyecto de OGR FEM2D
en.NewerInstalled=OGR FEM2D %1 is already installed, newer than this installer (%2). Uninstall it first to install an older version.
es.NewerInstalled=Ya está instalado OGR FEM2D %1, más nuevo que este instalador (%2). Desinstálelo antes para instalar una versión anterior.

; spec 032: the desktop shortcut only when asked for
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

; spec 032
[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#ExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#ExeName}"; Tasks: desktopicon

; spec 032: .ogrfem2d opens with the program; HKA follows the install mode
; (HKLM for all users, HKCU for the current one), and uninstalling removes it (RF-13)
[Registry]
Root: HKA; Subkey: "Software\Classes\.ogrfem2d"; ValueType: string; ValueName: ""; ValueData: "{#ProgId}"; Flags: uninsdeletevalue uninsdeletekeyifempty
Root: HKA; Subkey: "Software\Classes\.ogrfem2d\OpenWithProgids"; ValueType: string; ValueName: "{#ProgId}"; ValueData: ""; Flags: uninsdeletevalue uninsdeletekeyifempty
Root: HKA; Subkey: "Software\Classes\{#ProgId}"; ValueType: string; ValueName: ""; ValueData: "{cm:ProjectFileType}"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\{#ProgId}\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#ExeName},0"
Root: HKA; Subkey: "Software\Classes\{#ProgId}\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#ExeName}"" ""%1"""
Root: HKA; Subkey: "Software\Classes\Applications\{#ExeName}\SupportedTypes"; ValueType: string; ValueName: ".ogrfem2d"; ValueData: ""; Flags: uninsdeletekey

[Run]
Filename: "{app}\{#ExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[Code]
// spec 032: never install over a newer version (of either install mode).
const
  UninstallKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{{#AppGuid}}_is1';

function NewerVersionIn(RootKey: Integer; var Found: String): Boolean;
var
  Installed, Mine: Int64;
begin
  Result := False;
  if RegQueryStringValue(RootKey, UninstallKey, 'DisplayVersion', Found) then
    if StrToVersion(Found, Installed) and StrToVersion('{#AppVersion}', Mine) then
      Result := ComparePackedVersion(Installed, Mine) > 0;
end;

function InitializeSetup(): Boolean;
var
  Found: String;
begin
  Result := True;
  if NewerVersionIn(HKLM64, Found) or NewerVersionIn(HKCU, Found) then
  begin
    SuppressibleMsgBox(FmtMessage(CustomMessage('NewerInstalled'), [Found, '{#AppVersion}']),
      mbError, MB_OK, IDOK);
    Result := False;
  end;
end;
