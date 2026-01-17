import cv2
import numpy as np
import handtrackingmodule as htm
import time
import autopy
import ctypes
import pyautogui

# Initialize camera
wCam, hCam = 640, 640
cap = cv2.VideoCapture(0)
cap.set(3, wCam)
cap.set(4, hCam)

# Initialize hand detector
detector = htm.handDetector(maxHands=1)
wScr, hScr = autopy.screen.size()
frameR = 100  # Frame reduction
smoothening = 5
plocX, plocY = 0, 0
clocX, clocY = 0, 0

# State for zoom gesture (previous middle-finger Y)
pmidY = None

# Variables for click detection
pTime = 0
clickThreshold = 0.3  # Time threshold for click detection in seconds

while True:
    # Read frame from camera
    success, img = cap.read()
    if not success:
        break

    # Find hand landmarks
    img = detector.findHands(img)
    lmList, bbox = detector.findPosition(img, draw=False)

    if len(lmList) != 0:
        # Get tip of index and middle fingers
        x1, y1 = lmList[8][1:]  # Index finger tip
        x2, y2 = lmList[12][1:]  # Middle finger tip

        # Check which fingers are up
        fingers = detector.fingersUp()

        # Create a rectangle for mouse movement
        cv2.rectangle(img, (frameR, frameR), (wCam - frameR, hCam - frameR),
                    (800, 0, 800), 2)

        is_zoom = False

        # Moving mode: Thumb and index fingers up, middle down
        if fingers[0] == 1 and fingers[1] == 1 and fingers[2] == 0:
            # Convert coordinates to screen size
            x3 = np.interp(x1, (frameR, wCam - frameR), (0, wScr))
            y3 = np.interp(y1, (frameR, hCam - frameR), (0, hScr))

            # Smooth the movement
            clocX = plocX + (x3 - plocX) / smoothening
            clocY = plocY + (y3 - plocY) / smoothening

            # Move mouse
            autopy.mouse.move(wScr - clocX, clocY)
            cv2.circle(img, (x1, y1), 15, (255, 0, 255), cv2.FILLED)
            plocX, plocY = clocX, clocY

        # Clicking mode: Thumb, index, and middle fingers up
        elif fingers[0] == 1 and fingers[1] == 1 and fingers[2] == 1:
            # Find distance between fingers
            length, img, lineInfo = detector.findDistance(8, 12, img)
            if length < 30:  # If fingers are close
                cv2.circle(img, (lineInfo[4], lineInfo[5]), 15, (0, 255, 0), cv2.FILLED)
                # Perform click
                autopy.mouse.click()
                time.sleep(clickThreshold)  # Prevent multiple clicks

        # Zoom mode: Thumb down, index up, middle down
        elif fingers[0] == 0 and fingers[1] == 1 and fingers[2] == 0:
            is_zoom = True
            # Initialize previous middle Y on gesture start
            if pmidY is None:
                pmidY = y2
            else:
                # Compute vertical movement of middle finger
                deltaY = y2 - pmidY
                threshold = 15  # pixels to move before one scroll step
                if abs(deltaY) > threshold:
                    # Number of scroll steps (positive -> scroll up)
                    steps = int(abs(deltaY) / threshold)
                    # On Windows, mouse wheel delta is 120 per notch
                    def win_scroll(n_steps: int):
                        # n_steps positive => scroll up; negative => scroll down
                        ctypes.windll.user32.mouse_event(0x0800, 0, 0, int(n_steps) * 120, 0)

                    if deltaY < 0:
                        # Moved up on camera -> scroll up (zoom in)
                        win_scroll(steps)
                    else:
                        win_scroll(-steps)
                    pmidY = y2
                # If movement small, don't update pmidY to allow accumulation
            cv2.putText(img, 'Zoom Mode', (20, 90), cv2.FONT_HERSHEY_PLAIN, 2, (0, 200, 0), 2)

        # Right-click mode: Thumb up, index down, middle down
        elif fingers[0] == 1 and fingers[1] == 0 and fingers[2] == 0:
            cv2.putText(img, 'Right-Click Mode', (20, 130), cv2.FONT_HERSHEY_PLAIN, 2, (0, 0, 255), 2)
            # Perform right-click
            autopy.mouse.click(button=autopy.mouse.Button.RIGHT)
            time.sleep(clickThreshold)  # Prevent multiple clicks

        # Screenshot mode: All fingers up
        elif all(f == 1 for f in fingers):
            cv2.putText(img, 'Screenshot Mode', (20, 170), cv2.FONT_HERSHEY_PLAIN, 2, (255, 255, 0), 2)
            # Take screenshot
            screenshot = pyautogui.screenshot()
            screenshot.save('screenshot.png')
            time.sleep(1)  # Prevent multiple screenshots

        # Refresh mode: Only ring finger up
        elif fingers[3] == 1 and sum(fingers) == 1:
            cv2.putText(img, 'Refresh Mode', (20, 210), cv2.FONT_HERSHEY_PLAIN, 2, (255, 0, 255), 2)
            # Perform refresh (F5)
            pyautogui.hotkey('f5')
            time.sleep(1)  # Prevent multiple refreshes

        if not is_zoom:
            pmidY = None

    # Frame rate
    cTime = time.time()
    fps = 1 / (cTime - pTime)
    pTime = cTime
    cv2.putText(img, f'FPS: {int(fps)}', (20, 50), cv2.FONT_HERSHEY_PLAIN, 3, (512, 0, 0), 2)

    # Display
    cv2.imshow("Virtual Mouse", img)
    if cv2.waitKey(1) & 0xFF == ord('c'):
        break

# Cleanup
cap.release()
cv2.destroyAllWindows()