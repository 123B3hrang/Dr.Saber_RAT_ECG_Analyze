Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
strDir = fso.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = strDir

If fso.FileExists(strDir & "\dist\SaberECG.exe") Then
    WshShell.Run Chr(34) & strDir & "\dist\SaberECG.exe" & Chr(34), 0, False
ElseIf fso.FileExists(strDir & "\.venv\Scripts\pythonw.exe") Then
    WshShell.Run Chr(34) & strDir & "\.venv\Scripts\pythonw.exe" & Chr(34) & " " & Chr(34) & strDir & "\saber_nicegui.py" & Chr(34), 0, False
Else
    WshShell.Run "pythonw " & Chr(34) & strDir & "\saber_nicegui.py" & Chr(34), 0, False
End If
