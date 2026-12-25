; 安装程序。由 build.mjs 调用：SRC 程序目录，OUT 输出文件，VER 版本号，LIST 卸载清单（只删装进去的文件，不整个删目录）
Unicode true
!include "MUI2.nsh"
Name "风过青湾"
OutFile "${OUT}"
InstallDir "$LOCALAPPDATA\Programs\WindBay"
InstallDirRegKey HKCU "Software\WindBay" "Dir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
SetCompressorDictSize 64
VIProductVersion "${VER}.0"
VIAddVersionKey /LANG=0 "ProductName" "风过青湾"
VIAddVersionKey /LANG=0 "FileDescription" "风过青湾 安装程序"
VIAddVersionKey /LANG=0 "FileVersion" "${VER}"
VIAddVersionKey /LANG=0 "LegalCopyright" ""
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\WindBay"
!define MUI_ICON "${ICON}"
!define MUI_UNICON "${ICON}"
!define MUI_FINISHPAGE_RUN "$INSTDIR\WindBay.exe"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "German"

Section
  SetOutPath "$INSTDIR"
  File /r "${SRC}/*.*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortCut "$DESKTOP\风过青湾.lnk" "$INSTDIR\WindBay.exe"
  CreateDirectory "$SMPROGRAMS\风过青湾"
  CreateShortCut "$SMPROGRAMS\风过青湾\风过青湾.lnk" "$INSTDIR\WindBay.exe"
  CreateShortCut "$SMPROGRAMS\风过青湾\使用说明.lnk" "$INSTDIR\使用说明.txt"
  WriteRegStr HKCU "Software\WindBay" "Dir" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "DisplayName" "风过青湾"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "${VER}"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\WindBay.exe"
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${KEY}" "EstimatedSize" ${SIZE}
  WriteRegDWORD HKCU "${KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  !include /CHARSET=UTF8 "${LIST}"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$DESKTOP\风过青湾.lnk"
  Delete "$SMPROGRAMS\风过青湾\风过青湾.lnk"
  Delete "$SMPROGRAMS\风过青湾\使用说明.lnk"
  RMDir "$SMPROGRAMS\风过青湾"
  DeleteRegKey HKCU "${KEY}"
  DeleteRegKey HKCU "Software\WindBay"
SectionEnd
