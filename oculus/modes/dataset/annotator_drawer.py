import cv2

class AnnotatorDrawer():

    def __init__(self):
        pass

    #
    def drawing_start(self, img_path):
        img = cv2.imread(img_path)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = cv2.resize(img, (1600, 900), interpolation=cv2.INTER_AREA)
        return img

    #
    def drawing(self, img, mode, start_point, end_point, obb_1_point=None, obb_2_point=None, obb_3_point=None, obb_4_point=None):
        _img = img.copy()
        if mode == 'obb_1':
            cv2.line(_img, start_point, end_point, (255, 255, 0), 2)
            cv2.line(_img, start_point, obb_1_point, (255, 255, 0), 2)
            cv2.line(_img, end_point, obb_2_point, (255, 255, 0), 2)
            cv2.line(_img, obb_1_point, obb_2_point, (255, 255, 0), 2)
        if mode == 'obb_2':
            cv2.line(_img, start_point, end_point, (255, 255, 0), 2)
            cv2.line(_img, obb_3_point, obb_1_point, (255, 255, 0), 2)
            cv2.line(_img, obb_4_point, obb_2_point, (255, 255, 0), 2)
            cv2.line(_img, obb_1_point, obb_2_point, (255, 255, 0), 2)
            cv2.line(_img, obb_3_point, obb_4_point, (255, 255, 0), 2)
        if mode == 'line':
            cv2.line(_img, (start_point[0], start_point[1]), (end_point[0], end_point[1]), (255, 255, 0), 2)
        if mode == 'rectangle':
            cv2.rectangle(_img, start_point, end_point, (255, 255, 0), 2)
        if mode == 'circle':
            k_01 = abs(end_point[0] - start_point[0])
            k_02 = abs(end_point[1] - start_point[1])
            hyp = math.hypot(k_01, k_02)
            circle_radius = int(round(hyp / 2, 0))
            circle_center_x = start_point[0] + int(round((end_point[0] - start_point[0]) / 2, 0))
            circle_center_y = start_point[1] + int(round((end_point[1] - start_point[1]) / 2, 0))

            cv2.circle(_img, (circle_center_x, circle_center_y), circle_radius, (255, 255, 0), 2)
            l = 10
            cv2.line(_img, (circle_center_x - l, circle_center_y), (circle_center_x + l, circle_center_y), (255, 0, 0), 2)  # отрисовка горизонтальной линии центра лимба
            cv2.line(_img, (circle_center_x, circle_center_y - l), (circle_center_x, circle_center_y + l), (255, 0, 0), 2)  # отрисовка вертикальной линии центра лимба

        return _img
