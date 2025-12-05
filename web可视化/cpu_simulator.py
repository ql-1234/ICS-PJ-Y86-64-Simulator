import re

class Y86Simulator:
    def __init__(self):
        self.reg = [0] * 15
        self.PC = 0
        self.STAT = 1  # 1:正常，2:halt，3:地址异常/非法指令
        self.CC = {'ZF': 1, 'SF': 0, 'OF': 0}
        self.memory = {}  # 字节地址 -> 字节值
        self.output_log = []
        
        self.reg_names = ['rax', 'rcx', 'rdx', 'rbx', 'rsp', 'rbp', 'rsi', 'rdi',
                         'r8', 'r9', 'r10', 'r11', 'r12', 'r13', 'r14']
        
    def to_signed(self, value):
        """将64位无符号整数转换为有符号整数"""
        value = value & 0xFFFFFFFFFFFFFFFF
        if value >= 0x8000000000000000:
            return value - 0x10000000000000000
        return value
    
    def check_memory_address(self, address):
        """检查内存地址是否有效"""
        if address < 0:
            return False
        return True
    
    def read_memory_byte(self, address):
        """读取一个字节的内存"""
        return self.memory.get(address, 0)
    
    def read_memory_qword(self, address):
        """读取8字节（64位）内存值，小端序"""
        value = 0
        for i in range(8):
            byte_addr = address + i
            byte_val = self.memory.get(byte_addr, 0)
            value |= (byte_val << (i * 8))
        return self.to_signed(value)
    
    def write_memory_qword(self, address, value):
        """写入8字节（64位）到内存，小端序"""
        value = value & 0xFFFFFFFFFFFFFFFF
        for i in range(8):
            byte_addr = address + i
            byte_val = (value >> (i * 8)) & 0xFF
            if byte_val != 0:
                self.memory[byte_addr] = byte_val
            elif byte_addr in self.memory:
                del self.memory[byte_addr]
        return True
    
    def get_reg(self, reg_id):
        """获取寄存器值"""
        if 0 <= reg_id < 15:
            return self.reg[reg_id]
        return 0
    
    def set_reg(self, reg_id, value):
        """设置寄存器值，进行64位截断"""
        if 0 <= reg_id < 15:
            self.reg[reg_id] = value & 0xFFFFFFFFFFFFFFFF
    
    def update_cc(self, result, overflow=False):
        """更新条件码"""
        result_64 = result & 0xFFFFFFFFFFFFFFFF
        self.CC['ZF'] = 1 if result_64 == 0 else 0
        self.CC['SF'] = 1 if (result_64 >> 63) & 1 else 0
        self.CC['OF'] = 1 if overflow else 0
    
    def parse_yo_file(self, content):
        """解析.yo文件"""
        lines = content.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
                
            match = re.match(r'0x([0-9a-f]+):\s+([0-9a-f]+)', line)
            if match:
                addr = int(match.group(1), 16)
                hex_str = match.group(2)
                
                bytes_list = []
                for i in range(0, len(hex_str), 2):
                    byte_str = hex_str[i:i+2]
                    byte_val = int(byte_str, 16)
                    bytes_list.append(byte_val)
                
                for i, byte_val in enumerate(bytes_list):
                    self.memory[addr + i] = byte_val
    
    def fetch_byte(self):
        """从PC位置读取一个字节"""
        byte_val = self.memory.get(self.PC, 0)
        self.PC += 1
        return byte_val
    
    def fetch_qword(self):
        """从PC位置读取8个字节"""
        value = 0
        for i in range(8):
            byte_val = self.fetch_byte()
            value |= (byte_val << (i * 8))
        return self.to_signed(value)
    
    def execute_instruction(self):
        """执行一条指令"""
        if self.STAT != 1:
            return False
            
        # 记录执行前的PC
        instruction_start_pc = self.PC
        
        # 读取指令操作码
        icode_ifun = self.fetch_byte()
        icode = (icode_ifun >> 4) & 0xF
        ifun = icode_ifun & 0xF
        
        # 根据指令类型执行
        if icode == 0x0:  # halt
            self.STAT = 2
            self.PC = instruction_start_pc
            self.log_state(instruction_start_pc)
            return False
            
        elif icode == 0x1:  # nop
            pass
            
        elif icode == 0x2:  # rrmovq / cmovXX
            rA_rB = self.fetch_byte()
            rA = (rA_rB >> 4) & 0xF
            rB = rA_rB & 0xF
            
            cond = False
            if ifun == 0x0:  # rrmovq
                cond = True
            elif ifun == 0x1:  # cmovle
                cond = (self.CC['ZF'] == 1) or (self.CC['SF'] != self.CC['OF'])
            elif ifun == 0x2:  # cmovl
                cond = self.CC['SF'] != self.CC['OF']
            elif ifun == 0x3:  # cmove
                cond = self.CC['ZF'] == 1
            elif ifun == 0x4:  # cmovne
                cond = self.CC['ZF'] == 0
            elif ifun == 0x5:  # cmovge
                cond = self.CC['SF'] == self.CC['OF']
            elif ifun == 0x6:  # cmovg
                cond = (self.CC['ZF'] == 0) and (self.CC['SF'] == self.CC['OF'])
            
            if cond:
                val = self.get_reg(rA)
                self.set_reg(rB, val)
                
        elif icode == 0x3:  # irmovq
            rA_rB = self.fetch_byte()
            rB = rA_rB & 0xF
            val = self.fetch_qword()
            self.set_reg(rB, val)
            
        elif icode == 0x4:  # rmmovq
            rA_rB = self.fetch_byte()
            rA = (rA_rB >> 4) & 0xF
            rB = rA_rB & 0xF
            disp = self.fetch_qword()
            addr = self.get_reg(rB) + disp
            
            # 检查目标地址是否有效
            if not self.check_memory_address(addr) or not self.check_memory_address(addr + 7):
                self.STAT = 3
                self.PC = instruction_start_pc
                self.log_state(instruction_start_pc)
                return False
            
            val = self.get_reg(rA)
            self.write_memory_qword(addr, val)
            
        elif icode == 0x5:  # mrmovq
            rA_rB = self.fetch_byte()
            rA = (rA_rB >> 4) & 0xF
            rB = rA_rB & 0xF
            disp = self.fetch_qword()
            addr = self.get_reg(rB) + disp
            
            # 检查源地址是否有效
            if not self.check_memory_address(addr) or not self.check_memory_address(addr + 7):
                self.STAT = 3
                self.PC = instruction_start_pc
                self.log_state(instruction_start_pc)
                return False
            
            val = self.read_memory_qword(addr)
            self.set_reg(rA, val)
            
        elif icode == 0x6:  # opq
            rA_rB = self.fetch_byte()
            rA = (rA_rB >> 4) & 0xF
            rB = rA_rB & 0xF
            
            valA = self.get_reg(rA)
            valB = self.get_reg(rB)
            result = 0
            overflow = False
            
            if ifun == 0x0:  # addq
                result_64 = (valA + valB) & 0xFFFFFFFFFFFFFFFF
                result = self.to_signed(result_64)
                
                signA = (valA >> 63) & 1
                signB = (valB >> 63) & 1
                signR = (result_64 >> 63) & 1
                overflow = (signA == signB) and (signA != signR)
                
            elif ifun == 0x1:  # subq
                result_64 = (valB - valA) & 0xFFFFFFFFFFFFFFFF
                result = self.to_signed(result_64)
                
                signB = (valB >> 63) & 1
                signA = (valA >> 63) & 1
                signR = (result_64 >> 63) & 1
                overflow = (signB != signA) and (signB != signR)
                
            elif ifun == 0x2:  # andq
                result_64 = (valA & valB) & 0xFFFFFFFFFFFFFFFF
                result = self.to_signed(result_64)
                
            elif ifun == 0x3:  # xorq
                result_64 = (valA ^ valB) & 0xFFFFFFFFFFFFFFFF
                result = self.to_signed(result_64)
            
            self.update_cc(result_64, overflow)
            self.set_reg(rB, result_64)
            
        elif icode == 0x7:  # jXX
            dest = self.fetch_qword()
            
            cond = False
            if ifun == 0x0:  # jmp
                cond = True
            elif ifun == 0x1:  # jle
                cond = (self.CC['ZF'] == 1) or (self.CC['SF'] != self.CC['OF'])
            elif ifun == 0x2:  # jl
                cond = self.CC['SF'] != self.CC['OF']
            elif ifun == 0x3:  # je
                cond = self.CC['ZF'] == 1
            elif ifun == 0x4:  # jne
                cond = self.CC['ZF'] == 0
            elif ifun == 0x5:  # jge
                cond = self.CC['SF'] == self.CC['OF']
            elif ifun == 0x6:  # jg
                cond = (self.CC['ZF'] == 0) and (self.CC['SF'] == self.CC['OF'])
            
            if cond:
                self.PC = dest
                
        elif icode == 0x8:  # call
            dest = self.fetch_qword()
            ret_addr = self.PC
            
            # 先计算新的rsp值
            rsp = self.get_reg(4)
            new_rsp = rsp - 8
            
            # 检查栈地址是否有效
            if not self.check_memory_address(new_rsp) or not self.check_memory_address(new_rsp + 7):
                # 即使地址无效，也更新rsp
                self.set_reg(4, new_rsp)
                self.STAT = 3
                self.PC = instruction_start_pc
                self.log_state(instruction_start_pc)
                return False
            
            # 更新rsp并写入返回地址
            self.set_reg(4, new_rsp)
            self.write_memory_qword(new_rsp, ret_addr)
            self.PC = dest
            
        elif icode == 0x9:  # ret
            rsp = self.get_reg(4)
            
            # 检查栈地址是否有效
            if not self.check_memory_address(rsp) or not self.check_memory_address(rsp + 7):
                self.STAT = 3
                self.PC = instruction_start_pc
                self.log_state(instruction_start_pc)
                return False
            
            ret_addr = self.read_memory_qword(rsp)
            self.set_reg(4, rsp + 8)
            self.PC = ret_addr
            
        elif icode == 0xA:  # pushq
            rA_rB = self.fetch_byte()
            rA = (rA_rB >> 4) & 0xF
            val = self.get_reg(rA)
            
            # 先计算新的rsp值并更新
            rsp = self.get_reg(4)
            new_rsp = rsp - 8
            self.set_reg(4, new_rsp)  
            
            # 检查栈地址是否有效
            if not self.check_memory_address(new_rsp) or not self.check_memory_address(new_rsp + 7):
                self.STAT = 3
                self.PC = instruction_start_pc
                self.log_state(instruction_start_pc)
                return False
            
            # 写入值到内存
            self.write_memory_qword(new_rsp, val)
            
        elif icode == 0xB:  # popq
            rA_rB = self.fetch_byte()
            rA = (rA_rB >> 4) & 0xF
            
            rsp = self.get_reg(4)
            
            # 检查栈地址是否有效
            if not self.check_memory_address(rsp) or not self.check_memory_address(rsp + 7):
                self.STAT = 3
                self.PC = instruction_start_pc
                self.log_state(instruction_start_pc)
                return False
            
            val = self.read_memory_qword(rsp)
            new_rsp = rsp + 8
            
            # 先更新栈指针
            self.set_reg(4, new_rsp)
            
            # 然后设置目标寄存器
            if rA == 4:  # popq %rsp的特殊情况
                self.set_reg(rA, val)
            else:
                self.set_reg(rA, val)
            
        else:
            self.STAT = 3
            self.PC = instruction_start_pc
            self.log_state(instruction_start_pc)
            return False
        
        # 记录状态
        self.log_state(instruction_start_pc)
        return True
    
    def log_state(self, instruction_pc):
        """记录当前状态"""
        # 构建寄存器字典
        reg_dict = {}
        for i in range(15):
            reg_name = self.reg_names[i]
            reg_value = self.to_signed(self.get_reg(i))
            reg_dict[reg_name] = reg_value
        
        # 构建内存字典
        mem_dict = {}
        
        # 收集所有内存地址
        all_addresses = sorted(self.memory.keys())
        
        # 按8字节对齐
        aligned_groups = {}
        for addr in all_addresses:
            base_addr = addr - (addr % 8)
            if base_addr not in aligned_groups:
                aligned_groups[base_addr] = []
            aligned_groups[base_addr].append(addr)
        
        # 读取每个对齐组
        for base_addr in sorted(aligned_groups.keys()):
            value = 0
            for offset in range(8):
                byte_addr = base_addr + offset
                if byte_addr in self.memory:
                    byte_val = self.memory[byte_addr]
                else:
                    byte_val = 0
                value |= (byte_val << (offset * 8))
            
            signed_value = self.to_signed(value)
            if signed_value != 0:
                mem_dict[str(base_addr)] = signed_value
        
        # 记录状态
        state = {
            "PC": self.PC,
            "REG": reg_dict,
            "MEM": mem_dict,
            "CC": self.CC.copy(),
            "STAT": self.STAT
        }
        
        self.output_log.append(state)
    
    def run(self, yo_content):
        """运行程序"""
        self.reg = [0] * 15
        self.PC = 0
        self.STAT = 1
        self.CC = {'ZF': 1, 'SF': 0, 'OF': 0}
        self.memory = {}
        self.output_log = []
        
        self.parse_yo_file(yo_content)
        
        while self.STAT == 1:
            if not self.execute_instruction():
                break
    
    def get_output(self):
        """获取输出日志"""
        return self.output_log