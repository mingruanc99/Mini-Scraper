# cmd: Get-Content input.txt -Encoding UTF8 | Select-Object -Unique | Set-Content output.txt -Encoding UTF8
# Tên file đầu vào và đầu ra
input_file = 'input.txt'
output_file = 'output.txt'

def remove_duplicates():
    try:
        # Đọc file với chuẩn UTF-8
        with open(input_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # Lọc khoảng trắng thừa và bỏ dòng trống
        cleaned_lines = [line.strip() for line in lines if line.strip()]
        
        # Lọc trùng lặp nhưng VẪN GIỮ NGUYÊN THỨ TỰ ban đầu
        unique_lines = list(dict.fromkeys(cleaned_lines))
        
        # Lưu ra file mới
        with open(output_file, 'w', encoding='utf-8') as f:
            for line in unique_lines:
                f.write(line + '\n')
                
        print(f"Hoàn thành!")
        print(f"Tổng số ban đầu: {len(cleaned_lines)} dòng")
        print(f"Sau khi lọc trùng còn: {len(unique_lines)} dòng")
        
    except FileNotFoundError:
        print(f" Không tìm thấy file '{input_file}'.")

# Chạy hàm
remove_duplicates()
