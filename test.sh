# python test.py --bin ./cpu
# python test.py --bin "python cpu.py"
# or customize your testing command

echo "测试Y86模拟器..."
python test.py --bin "python cpu.py"
echo -e "\n\n===============================\n\n"
echo "测试web可视化..."
cd web可视化;python app.py