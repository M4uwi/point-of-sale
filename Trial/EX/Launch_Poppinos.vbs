' Option Explicit

' Dim objShell, fso, strPath, strBatchFile, strProcess
' Set objShell = CreateObject("WScript.Shell")
' Set fso = CreateObject("Scripting.FileSystemObject")

' ' 1. SETUP PATHS
' ' Gets the folder where this VBS script is saved
' strPath = fso.GetParentFolderName(WScript.ScriptFullName)
' objShell.CurrentDirectory = strPath
' strBatchFile = "Run_Poppinos.bat"

' ' 2. CHECK IF FILES EXIST
' ' Prevents "Silent Failure" if the batch file was accidentally moved/deleted
' If Not fso.FileExists(strBatchFile) Then
'     MsgBox "CRITICAL ERROR: " & strBatchFile & " not found in: " & vbCrLf & strPath, 16, "Poppinos POS System"
'     WScript.Quit
' End If

' ' 3. PREVENT MULTIPLE INSTANCES
' ' Checks if the POS is already running to avoid messy database locks
' strProcess = "pythonw.exe"
' If IsProcessRunning(strProcess) Then
'     Dim ans
'     ans = MsgBox("Poppinos POS appears to be already running." & vbCrLf & "Do you want to launch another window?", 36, "System Alert")
'     If ans = 7 Then WScript.Quit ' 7 = No
' End If

' ' 4. LAUNCH SILENTLY
' ' 0 = Hide window, False = Don't wait for it to finish
' On Error Resume Next
' objShell.Run "cmd /c " & strBatchFile, 0, False

' If Err.Number <> 0 Then
'     MsgBox "Failed to launch the system. Error: " & Err.Description, 48, "Launcher Error"
' End If

' ' --- Helper Function ---
' Function IsProcessRunning(exeName)
'     Dim objWMIService, colProcess
'     Set objWMIService = GetObject("winmgmts:{impersonationLevel=impersonate}!\\.\root\cimv2")
'     Set colProcess = objWMIService.ExecQuery("Select * from Win32_Process Where Name = '" & exeName & "'")
'     IsProcessRunning = colProcess.Count > 0
' End Function

On Error Resume Next
Set WshShell = CreateObject("WScript.Shell")

' 1. EXACT PATH TO YOUR FOLDER
' Check this carefully! If your folder name has spaces, VBS needs it exactly like this.
strPath = "C:\Users\kyend\OneDrive\Documents\Poppinos 2"

' Change directory to your project folder
WshShell.CurrentDirectory = strPath

' 2. RUN COMMAND
' We use "py" instead of "python" as it is more reliable on most Windows installs.
' 0 = Hide window, True = Wait for it to finish (changed to False for app launch)
Return = WshShell.Run("py app.py", 0, False)

' 3. ERROR CHECKING
If Err.Number <> 0 Then
    MsgBox "Error Launching Poppinos POS!" & vbCrLf & _
           "Error Number: " & Err.Number & vbCrLf & _
           "Description: " & Err.Description & vbCrLf & _
           "Check if Python is installed and the folder path is correct.", 16, "Launch Failure"
End If

Set WshShell = Nothing