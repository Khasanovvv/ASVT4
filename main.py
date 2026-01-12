import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
from typing import Dict, List, Tuple, Optional


class LogicGate:
    def __init__(self, gate_type: str, x: int, y: int, gate_id: str):
        self.gate_type = gate_type
        self.x = x
        self.y = y
        self.id = gate_id
        self.inputs = []
        self.output = None
        self.value = None

    def compute(self, input_values: List[bool]) -> bool:
        if not input_values:
            return False

        if self.gate_type == "AND":
            return all(input_values)
        elif self.gate_type == "OR":
            return any(input_values)
        elif self.gate_type == "NOT":
            return not input_values[0]
        elif self.gate_type == "NAND":
            return not all(input_values)
        elif self.gate_type == "NOR":
            return not any(input_values)
        elif self.gate_type == "XOR":
            result = input_values[0]
            for val in input_values[1:]:
                result = result != val
            return result
        elif self.gate_type == "XNOR":
            result = input_values[0]
            for val in input_values[1:]:
                result = result == val
            return result
        return False


class InputNode:
    def __init__(self, x: int, y: int, node_id: str, value: bool = False):
        self.x = x
        self.y = y
        self.id = node_id
        self.value = value
        self.connections = []


class OutputNode:
    def __init__(self, x: int, y: int, node_id: str):
        self.x = x
        self.y = y
        self.id = node_id
        self.value = None
        self.connections = []


class LogicSimulator:
    def __init__(self):
        self.gates: Dict[str, LogicGate] = {}
        self.input_nodes: Dict[str, InputNode] = {}
        self.output_nodes: Dict[str, OutputNode] = {}
        self.connections: List[Tuple[str, str]] = []
        self.next_gate_id = 1
        self.next_input_id = 1
        self.next_output_id = 1

    def add_gate(self, gate_type: str, x: int, y: int) -> str:
        gate_id = f"G{self.next_gate_id}"
        self.gates[gate_id] = LogicGate(gate_type, x, y, gate_id)
        self.next_gate_id += 1
        return gate_id

    def add_input(self, x: int, y: int) -> str:
        input_id = f"I{self.next_input_id}"
        self.input_nodes[input_id] = InputNode(x, y, input_id)
        self.next_input_id += 1
        return input_id

    def add_output(self, x: int, y: int) -> str:
        output_id = f"O{self.next_output_id}"
        self.output_nodes[output_id] = OutputNode(x, y, output_id)
        self.next_output_id += 1
        return output_id

    def connect(self, from_id: str, to_id: str) -> bool:
        if (from_id, to_id) in self.connections:
            return False

        if from_id.startswith('I') and to_id.startswith('G'):
            if from_id in self.input_nodes and to_id in self.gates:
                self.connections.append((from_id, to_id))
                self.gates[to_id].inputs.append(from_id)
                return True

        elif from_id.startswith('G') and to_id.startswith('G'):
            if from_id in self.gates and to_id in self.gates:
                self.connections.append((from_id, to_id))
                self.gates[to_id].inputs.append(from_id)
                return True

        elif from_id.startswith('G') and to_id.startswith('O'):
            if from_id in self.gates and to_id in self.output_nodes:
                self.connections.append((from_id, to_id))
                return True

        return False

    def delete_element(self, element_id: str):
        self.connections = [(f, t) for f, t in self.connections
                            if f != element_id and t != element_id]

        for gate in self.gates.values():
            if element_id in gate.inputs:
                gate.inputs.remove(element_id)

        if element_id in self.gates:
            del self.gates[element_id]
        elif element_id in self.input_nodes:
            del self.input_nodes[element_id]
        elif element_id in self.output_nodes:
            del self.output_nodes[element_id]

    def evaluate(self, input_values: Dict[str, bool]) -> Dict[str, bool]:
        for input_id, value in input_values.items():
            if input_id in self.input_nodes:
                self.input_nodes[input_id].value = value

        computed = set(input_values.keys())
        last_size = -1

        while len(computed) > last_size:
            last_size = len(computed)

            for gate_id, gate in self.gates.items():
                if gate_id in computed:
                    continue

                all_inputs_computed = all(inp in computed for inp in gate.inputs)
                if all_inputs_computed:
                    input_vals = []
                    for inp_id in gate.inputs:
                        if inp_id.startswith('I'):
                            input_vals.append(self.input_nodes[inp_id].value)
                        else:
                            input_vals.append(self.gates[inp_id].value)

                    gate.value = gate.compute(input_vals)
                    computed.add(gate_id)

        result = {}
        for output_id, output_node in self.output_nodes.items():
            for from_id, to_id in self.connections:
                if to_id == output_id:
                    if from_id.startswith('G'):
                        output_node.value = self.gates[from_id].value
                        result[output_id] = self.gates[from_id].value
                    break

        return result

    def generate_truth_table(self) -> List[Dict]:
        if not self.input_nodes or not self.output_nodes:
            return []

        input_ids = sorted(self.input_nodes.keys())
        output_ids = sorted(self.output_nodes.keys())

        truth_table = []
        num_inputs = len(input_ids)

        for i in range(2 ** num_inputs):
            input_values = {}
            binary = format(i, f'0{num_inputs}b')

            for j, input_id in enumerate(input_ids):
                input_values[input_id] = bool(int(binary[j]))

            output_values = self.evaluate(input_values)

            row = {}
            for input_id in input_ids:
                row[input_id] = 1 if input_values[input_id] else 0
            for output_id in output_ids:
                row[output_id] = 1 if output_values.get(output_id, False) else 0

            truth_table.append(row)

        return truth_table


class LogicGateGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Логический симулятор вентилей")
        self.root.geometry("1400x800")
        self.root.configure(bg='#2b2b2b')

        self.simulator = LogicSimulator()
        self.selected_tool = None
        self.dragging = None
        self.connecting = None
        self.drag_offset_x = 0
        self.drag_offset_y = 0

        self.setup_ui()

    def setup_ui(self):
        # Основной фрейм
        main_frame = tk.Frame(self.root, bg='#3c3f41')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Панель инструментов слева
        tool_frame = tk.LabelFrame(main_frame, text="🛠️ ИНСТРУМЕНТЫ",
                                   bg='#3c3f41', fg='white', font=('Arial', 10, 'bold'),
                                   width=220, relief='raised', bd=2)
        tool_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))
        tool_frame.pack_propagate(False)

        # Заголовок панели инструментов
        header_label = tk.Label(tool_frame, text="ЛОГИЧЕСКИЙ СИМУЛЯТОР",
                                bg='#4c5052', fg='white', font=('Arial', 12, 'bold'),
                                pady=10)
        header_label.pack(fill=tk.X)

        # Кнопки инструментов
        tools = [
            ("🔴 Вход", self.select_input),
            ("🟢 Выход", self.select_output),
            ("🔷 AND", lambda: self.select_gate("AND")),
            ("🟢 OR", lambda: self.select_gate("OR")),
            ("🟡 NOT", lambda: self.select_gate("NOT")),
            ("🔶 NAND", lambda: self.select_gate("NAND")),
            ("🟠 NOR", lambda: self.select_gate("NOR")),
            ("💜 XOR", lambda: self.select_gate("XOR")),
            ("🔵 XNOR", lambda: self.select_gate("XNOR")),
            ("🔗 Соединение", self.select_connection),
            ("🗑️ Удалить", self.select_delete),
        ]

        for text, command in tools:
            btn = tk.Button(tool_frame, text=text, command=command,
                            bg='#4c5052', fg='white', font=('Arial', 10),
                            relief='flat', bd=1, padx=10, pady=8)
            btn.pack(fill=tk.X, padx=10, pady=3)
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg='#5c6062'))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg='#4c5052'))

        # Разделитель
        separator = tk.Frame(tool_frame, height=2, bg='#555555')
        separator.pack(fill=tk.X, padx=10, pady=10)

        # Кнопки управления
        control_frame = tk.Frame(tool_frame, bg='#3c3f41')
        control_frame.pack(fill=tk.X, padx=10, pady=5)

        control_buttons = [
            ("📊 Таблица истинности", self.show_truth_table),
            ("🧹 Очистить всё", self.clear_all),
            ("💾 Сохранить", self.save_circuit),
            ("📂 Загрузить", self.load_circuit),
        ]

        for text, command in control_buttons:
            btn = tk.Button(control_frame, text=text, command=command,
                            bg='#2d78c4', fg='white', font=('Arial', 10, 'bold'),
                            relief='flat', bd=1, padx=10, pady=8)
            btn.pack(fill=tk.X, pady=3)
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg='#3d88d4'))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg='#2d78c4'))

        # Статус выбранного инструмента
        self.status_label = tk.Label(tool_frame, text="Выберите инструмент",
                                     bg='#3c3f41', fg='#cccccc', font=('Arial', 10),
                                     pady=10)
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X)

        # Область рисования
        self.canvas_frame = tk.LabelFrame(main_frame, text="🎯 СХЕМА",
                                          bg='#3c3f41', fg='white', font=('Arial', 10, 'bold'),
                                          relief='raised', bd=2)
        self.canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(self.canvas_frame, bg='#1e1e1e',
                                scrollregion=(0, 0, 2000, 2000),
                                highlightthickness=0)

        # Scrollbars
        v_scrollbar = tk.Scrollbar(self.canvas_frame, orient=tk.VERTICAL,
                                   command=self.canvas.yview, bg='#555555')
        h_scrollbar = tk.Scrollbar(self.canvas_frame, orient=tk.HORIZONTAL,
                                   command=self.canvas.xview, bg='#555555')
        self.canvas.configure(yscrollcommand=v_scrollbar.set,
                              xscrollcommand=h_scrollbar.set)

        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Привязка событий
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_canvas_release)
        self.canvas.bind("<Double-Button-1>", self.on_double_click)

        self.draw_grid()

    def draw_grid(self):
        """Рисует сетку на canvas"""
        for i in range(0, 2000, 20):
            self.canvas.create_line(i, 0, i, 2000, fill='#2d2d2d', tags='grid')
        for i in range(0, 2000, 20):
            self.canvas.create_line(0, i, 2000, i, fill='#2d2d2d', tags='grid')

    def select_input(self):
        self.selected_tool = "input"
        self.status_label.config(text="Инструмент: Вход")

    def select_output(self):
        self.selected_tool = "output"
        self.status_label.config(text="Инструмент: Выход")

    def select_gate(self, gate_type):
        self.selected_tool = ("gate", gate_type)
        self.status_label.config(text=f"Инструмент: {gate_type}")

    def select_connection(self):
        self.selected_tool = "connection"
        self.status_label.config(text="Инструмент: Соединение")

    def select_delete(self):
        self.selected_tool = "delete"
        self.status_label.config(text="Инструмент: Удаление")

    def on_canvas_click(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)

        if self.selected_tool == "input":
            input_id = self.simulator.add_input(x, y)
            self.draw_input(input_id, x, y)

        elif self.selected_tool == "output":
            output_id = self.simulator.add_output(x, y)
            self.draw_output(output_id, x, y)

        elif isinstance(self.selected_tool, tuple) and self.selected_tool[0] == "gate":
            gate_type = self.selected_tool[1]
            gate_id = self.simulator.add_gate(gate_type, x, y)
            self.draw_gate(gate_id, gate_type, x, y)

        elif self.selected_tool == "connection":
            element = self.find_element_at(x, y)
            if element:
                self.connecting = element

        elif self.selected_tool == "delete":
            element = self.find_element_at(x, y)
            if element:
                self.simulator.delete_element(element)
                self.redraw_circuit()

        else:
            # Проверяем, не начали ли мы перетаскивание
            element = self.find_element_at(x, y)
            if element:
                self.dragging = element
                # Запоминаем смещение относительно центра элемента
                elem_x, elem_y = self.get_element_position(element)
                self.drag_offset_x = elem_x - x
                self.drag_offset_y = elem_y - y

    def on_canvas_drag(self, event):
        if self.dragging:
            x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
            new_x = x + self.drag_offset_x
            new_y = y + self.drag_offset_y

            # Обновляем позицию элемента
            element_id = self.dragging
            if element_id.startswith('G'):
                self.simulator.gates[element_id].x = new_x
                self.simulator.gates[element_id].y = new_y
            elif element_id.startswith('I'):
                self.simulator.input_nodes[element_id].x = new_x
                self.simulator.input_nodes[element_id].y = new_y
            elif element_id.startswith('O'):
                self.simulator.output_nodes[element_id].x = new_x
                self.simulator.output_nodes[element_id].y = new_y

            self.redraw_circuit()

    def on_canvas_release(self, event):
        if self.connecting:
            x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
            target = self.find_element_at(x, y)

            if target and target != self.connecting:
                if self.simulator.connect(self.connecting, target):
                    self.redraw_circuit()
                else:
                    messagebox.showerror("Ошибка", "Невозможно создать соединение")

            self.connecting = None

        self.dragging = None

    def on_double_click(self, event):
        """Обработка двойного клика для переключения значения входов"""
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        element = self.find_element_at(x, y)

        if element and element.startswith('I'):
            # Переключаем значение входа
            current_val = self.simulator.input_nodes[element].value
            self.simulator.input_nodes[element].value = not current_val
            self.redraw_circuit()

    def find_element_at(self, x: int, y: int) -> Optional[str]:
        """Находит элемент в заданных координатах"""
        tolerance = 25

        for gate_id, gate in self.simulator.gates.items():
            if abs(gate.x - x) < tolerance and abs(gate.y - y) < tolerance:
                return gate_id

        for input_id, input_node in self.simulator.input_nodes.items():
            if abs(input_node.x - x) < tolerance and abs(input_node.y - y) < tolerance:
                return input_id

        for output_id, output_node in self.simulator.output_nodes.items():
            if abs(output_node.x - x) < tolerance and abs(output_node.y - y) < tolerance:
                return output_id

        return None

    def draw_input(self, input_id: str, x: int, y: int):
        """Рисует входной узел"""
        value = self.simulator.input_nodes[input_id].value
        color = '#ff4444' if value else '#cc0000'
        outline = '#ff9999' if value else '#666666'

        self.canvas.create_oval(x - 18, y - 18, x + 18, y + 18, fill=color,
                                outline=outline, width=2, tags=f"input_{input_id}")
        self.canvas.create_text(x, y, text="IN", fill='white', font=('Arial', 9, 'bold'),
                                tags=f"input_text_{input_id}")

        value_text = "1" if value else "0"
        self.canvas.create_text(x, y + 25, text=value_text, fill='white',
                                font=('Arial', 10, 'bold'), tags=f"input_value_{input_id}")

    def draw_output(self, output_id: str, x: int, y: int):
        """Рисует выходной узел"""
        value = self.simulator.output_nodes[output_id].value
        color = '#44ff44' if value else '#00cc00'
        outline = '#99ff99' if value else '#666666'

        self.canvas.create_oval(x - 18, y - 18, x + 18, y + 18, fill=color,
                                outline=outline, width=2, tags=f"output_{output_id}")
        self.canvas.create_text(x, y, text="OUT", fill='white', font=('Arial', 9, 'bold'),
                                tags=f"output_text_{output_id}")

        value_text = "1" if value else "0"
        self.canvas.create_text(x, y + 25, text=value_text, fill='white',
                                font=('Arial', 10, 'bold'), tags=f"output_value_{output_id}")

    def draw_gate(self, gate_id: str, gate_type: str, x: int, y: int):
        """Рисует логический вентиль"""
        colors = {
            'AND': '#4a86e8',
            'OR': '#6aa84f',
            'NOT': '#f1c232',
            'NAND': '#e69138',
            'NOR': '#cc4125',
            'XOR': '#b4a7d6',
            'XNOR': '#3d85c6'
        }

        color = colors.get(gate_type, '#666666')
        outline = '#ffffff'

        self.canvas.create_rectangle(x - 30, y - 25, x + 30, y + 25, fill=color,
                                     outline=outline, width=2, tags=f"gate_{gate_id}")
        self.canvas.create_text(x, y, text=gate_type, fill='white',
                                font=('Arial', 10, 'bold'), tags=f"gate_text_{gate_id}")

    def draw_connection(self, from_id: str, to_id: str):
        """Рисует соединение между элементами"""
        from_x, from_y = self.get_element_position(from_id)
        to_x, to_y = self.get_element_position(to_id)

        line_color = '#666666'
        if from_id.startswith('I'):
            value = self.simulator.input_nodes[from_id].value
            line_color = '#ff6666' if value else '#444444'
        elif from_id.startswith('G'):
            gate = self.simulator.gates[from_id]
            if gate.value is not None:
                line_color = '#66ff66' if gate.value else '#444444'

        self.canvas.create_line(from_x, from_y, to_x, to_y,
                                fill=line_color, width=2, arrow=tk.LAST,
                                tags=f"conn_{from_id}_{to_id}")

    def get_element_position(self, element_id: str) -> Tuple[int, int]:
        """Возвращает позицию элемента"""
        if element_id.startswith('G'):
            gate = self.simulator.gates[element_id]
            return gate.x, gate.y
        elif element_id.startswith('I'):
            input_node = self.simulator.input_nodes[element_id]
            return input_node.x, input_node.y
        elif element_id.startswith('O'):
            output_node = self.simulator.output_nodes[element_id]
            return output_node.x, output_node.y
        return (0, 0)

    def redraw_circuit(self):
        """Перерисовывает всю схему"""
        self.canvas.delete("all")
        self.draw_grid()

        for from_id, to_id in self.simulator.connections:
            self.draw_connection(from_id, to_id)

        for input_id, input_node in self.simulator.input_nodes.items():
            self.draw_input(input_id, input_node.x, input_node.y)

        for output_id, output_node in self.simulator.output_nodes.items():
            self.draw_output(output_id, output_node.x, output_node.y)

        for gate_id, gate in self.simulator.gates.items():
            self.draw_gate(gate_id, gate.gate_type, gate.x, gate.y)

    def show_truth_table(self):
        """Показывает таблицу истинности"""
        truth_table = self.simulator.generate_truth_table()

        if not truth_table:
            messagebox.showinfo("Информация", "Схема не содержит входов или выходов")
            return

        table_window = tk.Toplevel(self.root)
        table_window.title("Таблица истинности")
        table_window.geometry("800x500")
        table_window.configure(bg='#2b2b2b')

        header_label = tk.Label(table_window, text="ТАБЛИЦА ИСТИННОСТИ",
                                bg='#2b2b2b', fg='white', font=('Arial', 14, 'bold'),
                                pady=10)
        header_label.pack(fill=tk.X)

        table_frame = tk.Frame(table_window, bg='#2b2b2b')
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        columns = list(truth_table[0].keys())

        tree_frame = tk.Frame(table_frame, bg='#2b2b2b')
        tree_frame.pack(fill=tk.BOTH, expand=True)

        tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=20)

        for col in columns:
            display_name = "Вход" if col.startswith('I') else "Выход"
            tree.heading(col, text=f"{display_name} {col}")
            tree.column(col, width=80, anchor='center')

        for row in truth_table:
            values = [str(row[col]) for col in columns]
            tree.insert('', tk.END, values=values)

        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        close_btn = tk.Button(table_window, text="Закрыть",
                              command=table_window.destroy,
                              bg='#2d78c4', fg='white', font=('Arial', 10, 'bold'),
                              padx=20, pady=10)
        close_btn.pack(pady=10)

    def clear_all(self):
        """Очищает всю схему"""
        if messagebox.askyesno("Подтверждение", "Очистить всю схему?"):
            self.simulator = LogicSimulator()
            self.redraw_circuit()
            self.status_label.config(text="Схема очищена")

    def save_circuit(self):
        """Сохраняет схему в файл"""
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".json",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
                title="Сохранить схему"
            )
            print(f"Выбран файл для сохранения: {filename}")

            if filename:
                data = {
                    'gates': {gid: {'type': gate.gate_type, 'x': gate.x, 'y': gate.y}
                              for gid, gate in self.simulator.gates.items()},
                    'inputs': {iid: {'x': inp.x, 'y': inp.y, 'value': inp.value}
                               for iid, inp in self.simulator.input_nodes.items()},
                    'outputs': {oid: {'x': out.x, 'y': out.y, 'value': out.value}
                                for oid, out in self.simulator.output_nodes.items()},
                    'connections': self.simulator.connections,
                    'next_ids': {
                        'gate': self.simulator.next_gate_id,
                        'input': self.simulator.next_input_id,
                        'output': self.simulator.next_output_id
                    }
                }

                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)

                messagebox.showinfo("Успех", f"Схема успешно сохранена в файл:\n{filename}")
            else:
                print("Сохранение отменено пользователем")

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить файл: {e}")
            print(f"Ошибка при сохранении: {e}")

    def load_circuit(self):
        """Загружает схему из файла"""
        try:
            filename = filedialog.askopenfilename(
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
                title="Загрузить схему"
            )
            print(f"Выбран файл для загрузки: {filename}")

            if filename:
                with open(filename, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                new_simulator = LogicSimulator()

                if 'gates' in data:
                    for gid, gate_data in data['gates'].items():
                        new_simulator.gates[gid] = LogicGate(
                            gate_data['type'], gate_data['x'], gate_data['y'], gid
                        )

                if 'inputs' in data:
                    for iid, input_data in data['inputs'].items():
                        new_simulator.input_nodes[iid] = InputNode(
                            input_data['x'], input_data['y'], iid, input_data.get('value', False)
                        )

                if 'outputs' in data:
                    for oid, output_data in data['outputs'].items():
                        new_simulator.output_nodes[oid] = OutputNode(
                            output_data['x'], output_data['y'], oid
                        )
                        new_simulator.output_nodes[oid].value = output_data.get('value')

                if 'connections' in data:
                    new_simulator.connections = [tuple(conn) for conn in data['connections']]

                    for from_id, to_id in new_simulator.connections:
                        if to_id.startswith('G') and to_id in new_simulator.gates:
                            new_simulator.gates[to_id].inputs.append(from_id)

                if 'next_ids' in data:
                    new_simulator.next_gate_id = data['next_ids'].get('gate', 1)
                    new_simulator.next_input_id = data['next_ids'].get('input', 1)
                    new_simulator.next_output_id = data['next_ids'].get('output', 1)

                self.simulator = new_simulator
                self.redraw_circuit()
                messagebox.showinfo("Успех", f"Схема успешно загружена из файла:\n{filename}")
            else:
                print("Загрузка отменена пользователем")

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить файл: {e}")
            print(f"Ошибка при загрузке: {e}")


def main():
    root = tk.Tk()
    app = LogicGateGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
