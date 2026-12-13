; One exe, a start menu shortcut and an uninstaller, for 1 user by default.
; makensis -DNAME=.. -DVERSION=.. -DEXE=path -DICON=path -DOUTPUT=path installer.nsi
; -DSCHEME=.. also registers the url scheme of the app, a link of it starts the
; exe with the link as its argument.
; -DPER_MACHINE installs for every account into Program Files, with 1 admin
; prompt. With it:
;   -DSTART_AT_LOGIN starts the app at the sign in of every account.
;   -DSERVICE=<name> -DSERVICE_TITLE=<text> -DSERVICE_ENV=<NAME=value> also
;   installs the exe as a service of SYSTEM. It starts at boot and again 5
;   seconds after a stop with an error. The env value tells the exe to run as
;   the service.
; /S installs silently, which the updater never needs, it swaps the exe itself.

Unicode true
Name "${NAME}"
OutFile "${OUTPUT}"
!ifdef PER_MACHINE
  !define ROOT HKLM
  InstallDir "$PROGRAMFILES64\${NAME}"
  RequestExecutionLevel admin
!else
  !define ROOT HKCU
  InstallDir "$LOCALAPPDATA\Programs\${NAME}"
  RequestExecutionLevel user
!endif
InstallDirRegKey ${ROOT} "Software\${NAME}" "InstallDir"
SetCompressor /SOLID lzma
Icon "${ICON}"
UninstallIcon "${ICON}"

!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${NAME}"
!define RUN_KEY "Software\Microsoft\Windows\CurrentVersion\Run"

Page directory
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles

!macro Context
!ifdef PER_MACHINE
  SetShellVarContext all
  SetRegView 64
!endif
!macroend

; Every nsExec call leaves its exit code on the stack.
!macro Run COMMAND
  nsExec::ExecToLog '${COMMAND}'
  Pop $0
!macroend

Function .onInit
  !insertmacro Context
FunctionEnd

Function un.onInit
  !insertmacro Context
FunctionEnd

Section "Install"
  ; $1 is 1 on a first install, 0 on an update over an older one.
  StrCpy $1 1
  IfFileExists "$INSTDIR\${NAME}.exe" 0 +2
    StrCpy $1 0
!ifdef SERVICE
  ; Stop-Service waits until the service stopped and its exe is free.
  !insertmacro Run 'powershell.exe -NoProfile -Command "Stop-Service -Name ${SERVICE} -ErrorAction SilentlyContinue"'
!endif
  SetOutPath "$INSTDIR"
  ; A window of the app can still run the old exe. Windows lets a running exe
  ; be renamed, never replaced.
  Delete "$INSTDIR\${NAME}.old"
  Rename "$INSTDIR\${NAME}.exe" "$INSTDIR\${NAME}.old"
  File "/oname=${NAME}.exe" "${EXE}"
  Delete /REBOOTOK "$INSTDIR\${NAME}.old"
  WriteUninstaller "$INSTDIR\uninstall.exe"
  CreateDirectory "$SMPROGRAMS\${NAME}"
  CreateShortcut "$SMPROGRAMS\${NAME}\${NAME}.lnk" "$INSTDIR\${NAME}.exe"
  WriteRegStr ${ROOT} "Software\${NAME}" "InstallDir" "$INSTDIR"
  WriteRegStr ${ROOT} "${UNINSTALL_KEY}" "DisplayName" "${NAME}"
  WriteRegStr ${ROOT} "${UNINSTALL_KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr ${ROOT} "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\${NAME}.exe"
  WriteRegStr ${ROOT} "${UNINSTALL_KEY}" "UninstallString" "$INSTDIR\uninstall.exe"
  WriteRegStr ${ROOT} "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
!ifdef SCHEME
  WriteRegStr ${ROOT} "Software\Classes\${SCHEME}" "" "URL:${NAME}"
  WriteRegStr ${ROOT} "Software\Classes\${SCHEME}" "URL Protocol" ""
  WriteRegStr ${ROOT} "Software\Classes\${SCHEME}\DefaultIcon" "" "$INSTDIR\${NAME}.exe,0"
  WriteRegStr ${ROOT} "Software\Classes\${SCHEME}\shell\open\command" "" '"$INSTDIR\${NAME}.exe" "%1"'
!endif
!ifdef SERVICE
  ; create fails on an update, the service is there already, config sets the same.
  !insertmacro Run 'sc.exe create ${SERVICE} binPath= "\"$INSTDIR\${NAME}.exe\"" start= auto DisplayName= "${SERVICE_TITLE}"'
  !insertmacro Run 'sc.exe config ${SERVICE} binPath= "\"$INSTDIR\${NAME}.exe\"" start= auto DisplayName= "${SERVICE_TITLE}"'
  !insertmacro Run 'reg.exe add "HKLM\SYSTEM\CurrentControlSet\Services\${SERVICE}" /v Environment /t REG_MULTI_SZ /d "${SERVICE_ENV}" /f'
  !insertmacro Run 'sc.exe failure ${SERVICE} reset= 86400 actions= restart/5000/restart/5000/restart/5000'
  ; Also a stop that the service reports with an error code, not only a crash.
  !insertmacro Run 'sc.exe failureflag ${SERVICE} 1'
  !insertmacro Run 'sc.exe start ${SERVICE}'
!endif
!ifdef START_AT_LOGIN
  WriteRegStr HKLM "${RUN_KEY}" "${NAME}" '"$INSTDIR\${NAME}.exe"'
  ; The installer runs as admin. explorer starts the app as the account that
  ; signed in. An update leaves it to the running app, which starts itself again.
  StrCmp $1 1 0 +2
    Exec '"$WINDIR\explorer.exe" "$INSTDIR\${NAME}.exe"'
!endif
SectionEnd

Section "Uninstall"
!ifdef SERVICE
  !insertmacro Run 'powershell.exe -NoProfile -Command "Stop-Service -Name ${SERVICE} -ErrorAction SilentlyContinue"'
  !insertmacro Run 'sc.exe delete ${SERVICE}'
!endif
!ifdef START_AT_LOGIN
  DeleteRegValue HKLM "${RUN_KEY}" "${NAME}"
!endif
!ifdef PER_MACHINE
  ; The window of every account that signed in.
  !insertmacro Run 'taskkill.exe /F /IM ${NAME}.exe'
!endif
  Delete /REBOOTOK "$INSTDIR\${NAME}.exe"
  Delete "$INSTDIR\${NAME}.old"
  Delete "$INSTDIR\uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\${NAME}\${NAME}.lnk"
  RMDir "$SMPROGRAMS\${NAME}"
  DeleteRegKey ${ROOT} "Software\${NAME}"
  DeleteRegKey ${ROOT} "${UNINSTALL_KEY}"
!ifdef SCHEME
  DeleteRegKey ${ROOT} "Software\Classes\${SCHEME}"
!endif
SectionEnd
