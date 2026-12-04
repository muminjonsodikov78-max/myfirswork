import cv2
import sys

def main():
    print("Kamera tekshiruvi boshlandi. Chiqish uchun Q tugmasini bosing.")
    camera = None
    for backend in (cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY):
        cap = cv2.VideoCapture(0, backend)
        if cap.isOpened():
            ok, frame = cap.read()
            if ok and frame is not None:
                camera = cap
                break
            cap.release()

    if camera is None:
        print("XATO: 0-kamera ochilmadi. Kamera ruxsatlarini va boshqa dasturlar kamerani band qilmaganini tekshiring.")
        return 2

    print("OK: kamera ishlayapti.")
    while True:
        ok, frame = camera.read()
        if not ok:
            print("XATO: kameradan tasvir kelmayapti.")
            camera.release()
            cv2.destroyAllWindows()
            return 3
        cv2.imshow("HandProject - CAMERA TEST (Q = chiqish)", frame)
        if cv2.waitKey(1) & 0xFF in (ord("q"), ord("Q")):
            break

    camera.release()
    cv2.destroyAllWindows()
    print("Kamera testi tugadi.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
