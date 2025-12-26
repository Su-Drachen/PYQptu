import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image


# ================= 核心处理逻辑 =================

def remove_white_background_simple(img, threshold=240):
	"""简单去除白色背景"""
	img = img.convert("RGBA")
	datas = img.getdata()
	new_data = []
	for item in datas:
		# 如果 RGB 都接近白色 (>240)，设为透明
		if item[0] > threshold and item[1] > threshold and item[2] > threshold:
			new_data.append((255, 255, 255, 0))
		else:
			new_data.append(item)
	img.putdata(new_data)
	return img


def natural_sort_key(s):
	"""文件名自然排序"""
	return [int(text) if text.isdigit() else text.lower()
	        for text in re.split('([0-9]+)', s)]


def process_images(person_path, bg_folder, output_folder, status_callback):
	"""
	执行切图和合成逻辑
	status_callback: 用于更新界面状态文本的函数
	"""
	try:
		# 1. 检查背景图数量
		bg_files = [f for f in os.listdir(bg_folder) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
		bg_files.sort(key=natural_sort_key)

		if len(bg_files) < 9:
			messagebox.showerror("错误", f"背景文件夹中只有 {len(bg_files)} 张图片，需要至少 9 张！")
			return False

		if not os.path.exists(output_folder):
			os.makedirs(output_folder)

		status_callback("正在读取并处理人物图片...")

		# 2. 处理人像
		original_img = Image.open(person_path)
		img_transparent = remove_white_background_simple(original_img)

		# 3. 计算尺寸
		img_w, img_h = img_transparent.size
		block_size = int(img_h * 3 / 7)  # 核心算法
		canvas_w = block_size * 2
		canvas_h = block_size * 3

		status_callback(f"计算尺寸: 单格 {block_size}px")

		# 4. 创建透明画布并粘贴
		canvas = Image.new('RGBA', (canvas_w, canvas_h), (0, 0, 0, 0))
		# 左下角对齐
		paste_y = canvas_h - img_h
		canvas.paste(img_transparent, (0, paste_y))

		# 5. 切分人像 (3行2列)
		splits = []
		for row in range(3):
			for col in range(2):
				left = col * block_size
				upper = row * block_size
				right = left + block_size
				lower = upper + block_size
				splits.append(canvas.crop((left, upper, right, lower)))

		# 6. 合成九宫格
		# 映射关系: 格子索引 -> 切片索引
		overlay_map = {
			0: 0, 1: 1,
			3: 2, 4: 3,
			6: 4, 7: 5
		}

		status_callback("正在合成九宫格...")

		for i in range(9):
			bg_path = os.path.join(bg_folder, bg_files[i])
			bg_img = Image.open(bg_path).convert("RGBA")

			# 缩放背景图
			bg_resized = bg_img.resize((block_size, block_size), Image.Resampling.LANCZOS)

			# 叠加
			if i in overlay_map:
				split_idx = overlay_map[i]
				overlay_img = splits[split_idx]
				bg_resized.paste(overlay_img, (0, 0), overlay_img)

			# 保存
			save_name = f"{i + 1}.jpg"
			save_path = os.path.join(output_folder, save_name)
			bg_resized.convert("RGB").save(save_path, quality=95)
			status_callback(f"已生成: {save_name}")

		status_callback("处理完成！")
		return True

	except Exception as e:
		messagebox.showerror("运行错误", f"发生了错误:\n{str(e)}")
		return False


# ================= 图形界面逻辑 =================

class App:
	def __init__(self, root):
		self.root = root
		self.root.title("九宫格人像合成工具")
		self.root.geometry("500x350")

		# 变量存储路径
		self.person_path = tk.StringVar()
		self.bg_folder = tk.StringVar()
		self.out_folder = tk.StringVar()

		self.create_widgets()

	def create_widgets(self):
		# 容器 padding
		pad_opts = {'padx': 10, 'pady': 5}

		# --- 1. 人物图片选择 ---
		tk.Label(self.root, text="第一步：选择人物图片 (白底)").pack(anchor='w', padx=10)
		frame1 = tk.Frame(self.root)
		frame1.pack(fill='x', **pad_opts)

		tk.Entry(frame1, textvariable=self.person_path, width=40).pack(side='left', fill='x', expand=True)
		tk.Button(frame1, text="浏览...", command=self.select_person).pack(side='right', padx=5)

		# --- 2. 背景文件夹选择 ---
		tk.Label(self.root, text="第二步：选择背景图文件夹 (含9张图)").pack(anchor='w', padx=10)
		frame2 = tk.Frame(self.root)
		frame2.pack(fill='x', **pad_opts)

		tk.Entry(frame2, textvariable=self.bg_folder, width=40).pack(side='left', fill='x', expand=True)
		tk.Button(frame2, text="浏览...", command=self.select_bg).pack(side='right', padx=5)

		# --- 3. 输出文件夹选择 ---
		tk.Label(self.root, text="第三步：选择保存位置").pack(anchor='w', padx=10)
		frame3 = tk.Frame(self.root)
		frame3.pack(fill='x', **pad_opts)

		tk.Entry(frame3, textvariable=self.out_folder, width=40).pack(side='left', fill='x', expand=True)
		tk.Button(frame3, text="浏览...", command=self.select_out).pack(side='right', padx=5)

		# --- 4. 状态显示 ---
		self.status_label = tk.Label(self.root, text="准备就绪", fg="gray")
		self.status_label.pack(pady=10)

		# --- 5. 开始按钮 ---
		btn_start = tk.Button(self.root, text="开始合成", command=self.start_process,
		                      bg="#4CAF50", fg="white", font=("Arial", 12, "bold"), height=2)
		btn_start.pack(fill='x', padx=20, pady=10)

	# --- 按钮回调函数 ---
	def select_person(self):
		file_path = filedialog.askopenfilename(filetypes=[("Images", "*.jpg;*.jpeg;*.png")])
		if file_path:
			self.person_path.set(file_path)

	def select_bg(self):
		folder_path = filedialog.askdirectory()
		if folder_path:
			self.bg_folder.set(folder_path)

	def select_out(self):
		folder_path = filedialog.askdirectory()
		if folder_path:
			self.out_folder.set(folder_path)

	def update_status(self, text):
		self.status_label.config(text=text)
		self.root.update()  # 强制刷新界面

	def start_process(self):
		p_path = self.person_path.get()
		b_path = self.bg_folder.get()
		o_path = self.out_folder.get()

		if not p_path or not b_path or not o_path:
			messagebox.showwarning("提示", "请先填好所有的路径！")
			return

		# 运行核心逻辑
		success = process_images(p_path, b_path, o_path, self.update_status)

		if success:
			messagebox.showinfo("成功", f"处理完成！\n图片已保存至: {o_path}")
			self.update_status("处理完成")
		else:
			self.update_status("处理失败")


if __name__ == "__main__":
	root = tk.Tk()
	app = App(root)
	root.mainloop()