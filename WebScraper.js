async function scrapeAllPages() {
    let allTitles = [];
    let totalPages = 111; // Quét đủ 111 trang
    
    // class của tiêu đề chính
    let titleSelector = '.common-course-card .line-1'; 
    
    // class nút Next của Ant Design 
    let nextButtonSelector = '.ant-pagination-next'; 
    
    let delayMs = 2500; // Để 2.5 giây cho an toàn, giúp web load kịp 

    console.log("Bắt đầu quét dữ liệu. Vui lòng giữ mở tab này...");

    for (let i = 1; i <= totalPages; i++) {
        console.log(`Đang quét trang ${i}/${totalPages}...`);
        
        // 1. Quét tiêu đề trang hiện tại
        let titleElements = document.querySelectorAll(titleSelector);
        let titlesOnPage = Array.from(titleElements)
                                .map(el => el.innerText.trim())
                                .filter(text => text.length > 0);
        
        allTitles = allTitles.concat(titlesOnPage);

        // 2. Chuyển trang nếu chưa phải trang cuối
        if (i < totalPages) {
            let nextButton = document.querySelector(nextButtonSelector);
            
            // Ant design đôi khi thêm thuộc tính 'aria-disabled' hoặc class 'ant-pagination-disabled' khi hết trang
            if (nextButton && !nextButton.classList.contains('ant-pagination-disabled')) {
                nextButton.click(); 
                await new Promise(resolve => setTimeout(resolve, delayMs));
            } else {
                console.warn(`Nút Next bị ẩn hoặc không tìm thấy. Dừng sớm tại trang ${i}`);
                break;
            }
        }
    }

    console.log(`Đã xong! Tổng số tiêu đề đã quét: ${allTitles.length}`);
    
    // 3. Tự động tải file danh sách về máy
    if (allTitles.length > 0) {
        let textContent = allTitles.join('\n');
        let blob = new Blob([textContent], { type: 'text/plain;charset=utf-8' });
        let url = URL.createObjectURL(blob);
        let link = document.createElement('a');
        
        link.href = url;
        link.download = `danh_sach_khoa_hoc_${totalPages}_trang.txt`; 
        
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
    }
}

// Chạy kịch bản
scrapeAllPages();