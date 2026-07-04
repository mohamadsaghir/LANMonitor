Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

currentDir = fso.GetParentFolderName(WScript.ScriptFullName)
pythonScript = """" & currentDir & "\lan_monitor.py"""

' Determine Python executable path
pythonPath = "pythonw.exe"

' Check if pythonw is in the default installation path (for current user)
userProfile = WshShell.ExpandEnvironmentStrings("%USERPROFILE%")
python38_64 = userProfile & "\AppData\Local\Programs\Python\Python38\pythonw.exe"
python38_32 = userProfile & "\AppData\Local\Programs\Python\Python38-32\pythonw.exe"

' Test if pythonw is available in PATH
On Error Resume Next
WshShell.Run "pythonw.exe --version", 0, True
If Err.Number <> 0 Then
    ' pythonw is not in PATH, use default installation folder if it exists
    If fso.FileExists(python38_64) Then
        pythonPath = """" & python38_64 & """"
    ElseIf fso.FileExists(python38_32) Then
        pythonPath = """" & python38_32 & """"
    End If
End If
On Error GoTo 0

' Run the monitor script silently
WshShell.Run pythonPath & " " & pythonScript, 0, False
