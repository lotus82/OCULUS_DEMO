# =============================СРЕДНИЙ ФРЕЙМ====================================================================
'''
self.B_FRAME_2 = tk.Frame(self.BOTTOM_FRAME)
self.B_FRAME_2.pack(side="left", fill="none", expand=False)
self.B_FRAME_2.configure(background="#1a1a1a", border=2)

self.B_FRAME_2_0 = tk.Frame(self.B_FRAME_2)
self.B_FRAME_2_0.pack(side="left", fill="none", expand=False)
self.B_FRAME_2_0.configure(background="#fff")

self.B_FRAME_2_1 = tk.Frame(self.B_FRAME_2_0)
self.B_FRAME_2_1.pack(side="left", fill="none", expand=False)
self.B_FRAME_2_1.configure(background="#fff")

# кнопка "БЕЛЫЙ"
self.BTN_WHITE = tk.Button(self.B_FRAME_2_1, bg="#47bac1", image=self.images['btn_img_white_disable'], border=0, height=56, width=56)
self.BTN_WHITE.grid(row=0, column=0, padx=(10, 30), pady=(10, 5))
self.BTN_WHITE.bind('<Button-1>', lambda e, color="white": self.commands['__led_cam_click'](e, color))
self.BTN_WHITE.setvar('color', 'none')
# кнопка "КРАСНЫЙ"
self.BTN_RED = tk.Button(self.B_FRAME_2_1, bg="#47bac1", image=self.images['btn_img_red_disable'], border=0, height=56, width=56)
self.BTN_RED.grid(row=1, column=0, padx=(10, 30), pady=5)
self.BTN_RED.bind('<Button-1>', lambda e, color="red": self.commands['__led_cam_click'](e, color))
self.BTN_RED.setvar('color', 'none')
# кнопка "ЗЕЛЕНЫЙ"
self.BTN_GREEN = tk.Button(self.B_FRAME_2_1, bg="#47bac1", image=self.images['btn_img_green_disable'], border=0, height=56, width=56)
self.BTN_GREEN.grid(row=2, column=0, padx=(10, 30), pady=5)
self.BTN_GREEN.bind('<Button-1>', lambda e, color="green": self.commands['__led_cam_click'](e, color))
self.BTN_GREEN.setvar('color', 'none')
# кнопка "СИНИЙ"
self.BTN_BLUE = tk.Button(self.B_FRAME_2_1, bg="#47bac1", image=self.images['btn_img_blue_disable'], border=0, height=56, width=56)
self.BTN_BLUE.grid(row=3, column=0, padx=(10, 30), pady=(5, 10))
self.BTN_BLUE.bind('<Button-1>', lambda e, color="blue": self.commands['__led_cam_click'](e, color))
self.BTN_BLUE.setvar('color', 'none')



self.B_FRAME_2_2 = tk.Frame(self.B_FRAME_2_0)
self.B_FRAME_2_2.pack(side="left", fill="none", expand=False)
self.B_FRAME_2_2.configure(background="#fff")

# ----------------------------кнопки кольца---------------------------------------------------------------------
self.btn_off = tk.Button(self.B_FRAME_2_2, bg="#fff", image=self.images['btn_img_off'], border=0, height=56, width=56)
self.btn_off.grid(row=2, column=2, padx=0, pady=0, sticky=tk.W+tk.E)
self.btn_off.bind('<Button-1>', lambda e, angle="off": self.commands['__led_angle_click'](e, angle))
self.btn_off.setvar('angle', 'none')
self.btn_0 = tk.Button(self.B_FRAME_2_2, bg="#fff", image=self.images['btn_img_angle_disable'], border=0, height=56, width=56)
self.btn_0.grid(row=0, column=2, padx=0, pady=(0, 48), rowspan=2, sticky=tk.N+tk.S)
self.btn_0.bind('<Button-1>', lambda e, angle="0": self.commands['__led_angle_click'](e, angle))
self.btn_0.setvar('angle', 'none')
self.btn_45 = tk.Button(self.B_FRAME_2_2, bg="#fff", image=self.images['btn_img_angle_disable'], border=0, height=56, width=56)
self.btn_45.grid(row=1, column=3, padx=(10, 0), pady=0, columnspan=2, sticky=tk.W)
self.btn_45.bind('<Button-1>', lambda e, angle="45": self.commands['__led_angle_click'](e, angle))
self.btn_45.setvar('angle', 'none')
self.btn_90 = tk.Button(self.B_FRAME_2_2, bg="#fff", image=self.images['btn_img_angle_disable'], border=0, height=56, width=56)
self.btn_90.grid(row=2, column=4, padx=(38, 0), pady=0, sticky=tk.E)
self.btn_90.bind('<Button-1>', lambda e, angle="90": self.commands['__led_angle_click'](e, angle))
self.btn_90.setvar('angle', 'none')
self.btn_135 = tk.Button(self.B_FRAME_2_2, bg="#fff", image=self.images['btn_img_angle_disable'], border=0, height=56, width=56)
self.btn_135.grid(row=3, column=3, padx=(10, 0), pady=0, columnspan=2, sticky=tk.W)
self.btn_135.bind('<Button-1>', lambda e, angle="135": self.commands['__led_angle_click'](e, angle))
self.btn_135.setvar('angle', 'none')
self.btn_180 = tk.Button(self.B_FRAME_2_2, bg="#fff", image=self.images['btn_img_angle_disable'], border=0, height=56, width=56)
self.btn_180.grid(row=3, column=2, padx=0, pady=(48, 0), rowspan=2, sticky=tk.N+tk.S)
self.btn_180.bind('<Button-1>', lambda e, angle="180": self.commands['__led_angle_click'](e, angle))
self.btn_180.setvar('angle', 'none')
self.btn_225 = tk.Button(self.B_FRAME_2_2, bg="#fff", image=self.images['btn_img_angle_disable'], border=0, height=56, width=56)
self.btn_225.grid(row=3, column=0, padx=(0, 10), pady=(0, 0), columnspan=2, sticky=tk.E)
self.btn_225.bind('<Button-1>', lambda e, angle="225": self.commands['__led_angle_click'](e, angle))
self.btn_225.setvar('angle', 'none')
self.btn_270 = tk.Button(self.B_FRAME_2_2, bg="#fff", image=self.images['btn_img_angle_disable'], border=0, height=56, width=56)
self.btn_270.grid(row=2, column=0, padx=(0, 38), pady=0, sticky=tk.W)
self.btn_270.bind('<Button-1>', lambda e, angle="270": self.commands['__led_angle_click'](e, angle))
self.btn_270.setvar('angle', 'none')
self.btn_315 = tk.Button(self.B_FRAME_2_2, bg="#fff", image=self.images['btn_img_angle_disable'], border=0, height=56, width=56)
self.btn_315.grid(row=1, column=0, padx=(0, 10), pady=0, columnspan=2, sticky=tk.E)
self.btn_315.bind('<Button-1>', lambda e, angle="315": self.commands['__led_angle_click'](e, angle))
self.btn_315.setvar('angle', 'none')

self.B_FRAME_2_3 = tk.Frame(self.B_FRAME_2_0)
self.B_FRAME_2_3.pack(side="right", fill="none", expand=False)
self.B_FRAME_2_3.configure(background="#fff")

# кнока "ИНРАКРАСНЫЙ"
self.BTN_IR = tk.Button(self.B_FRAME_2_3, bg="#47bac1", image=self.images['btn_img_ir_disable'], border=0, height=56, width=56)
self.BTN_IR.grid(row=1, column=0, padx=(30, 10), pady=5)
self.BTN_IR.bind('<Button-1>', lambda e, color="ir": self.commands['__led_cam_click'](e, color))
self.BTN_IR.setvar('color', 'none')
# кнопка "ВСПЫШКА"
self.BTN_FLASH = tk.Button(self.B_FRAME_2_3, bg="#47bac1", image=self.images['btn_img_flash_disable'], border=0, height=56, width=56)
self.BTN_FLASH.grid(row=2, column=0, padx=(30, 10), pady=5)
self.BTN_FLASH.bind('<Button-1>', lambda e, color="flash": self.commands['__led_cam_click'](e, color))
self.BTN_FLASH.setvar('color', 'none')
# кнопка "КОЛЬЦО"
self.BTN_RING = tk.Button(self.B_FRAME_2_3, bg="#47bac1", image=self.images['btn_img_ring_disable'], border=0, height=56, width=56)
self.BTN_RING.grid(row=3, column=0, padx=(30, 10), pady=5)
self.BTN_RING.bind('<Button-1>', lambda e, color="ring": self.commands['__led_cam_click'](e, color))
self.BTN_RING.setvar('color', 'none')
'''