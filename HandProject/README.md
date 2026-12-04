# HandProject

Real-time webcam hand tracking rendered as a green neon skeleton on a black background for projector use.

## Windows PowerShell

```powershell
cd "$HOME\Desktop\HandProject"
py -m pip install -r requirements.txt
py hand_projector.py
```

The first run downloads the official MediaPipe Hand Landmarker model automatically.

- Press **F** to toggle fullscreen.
- Press **ESC** to exit.
- Change `OFFSET_Y` near the top of the Python file to move the projected hand higher.
- Change `SCALE` to resize the hand.

Connect the projector, press **Win + P**, choose **Extend**, then drag the program window to the projector and press F.

Note: a normal projector needs a physical surface for the image. It cannot make a visible image floating in empty air.
