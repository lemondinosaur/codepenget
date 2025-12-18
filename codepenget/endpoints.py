from codepenget.utils import export_pen_as_zip_sync as export_pen_as_zip
import sys
import os

def download():
    if len(sys.argv) < 2:
        print('用法: codepenget <codepen_url>')
        print('示例: codepenget "https://codepen.io/cbolson/pen/JoXQJNq"')
        print('\n选项:')
        print('  --dir <路径>    指定下载目录')
        return
    
    url = sys.argv[1]
    
    if url in ['--help', '-h', 'help']:
        download()
        return
    
    if not url.startswith('http'):
        print('请输入有效的URL')
        return
    
    download_dir = None
    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == '--dir' and i + 1 < len(sys.argv):
            download_dir = sys.argv[i + 1]
            if not os.path.exists(download_dir):
                os.makedirs(download_dir, exist_ok=True)
            i += 2
        else:
            i += 1
    
    print(f'目标: {url}')
    if download_dir:
        print(f'下载目录: {download_dir}')
    
    print("开始导出...")
    zip_path = export_pen_as_zip(url, download_dir)
    
    if zip_path:
        print(f'\n导出成功！')
        print(f'文件: {os.path.abspath(zip_path)}')
        
        try:
            size_bytes = os.path.getsize(zip_path)
            size_mb = size_bytes / (1024 * 1024)
            if size_mb >= 1:
                print(f'大小: {size_mb:.2f} MB')
            else:
                size_kb = size_bytes / 1024
                print(f'大小: {size_kb:.0f} KB')
        except:
            pass
            
        print(f'\n解压: unzip "{zip_path}"')
    else:
        print('\n导出失败')
        print('\n可能原因:')
        print('  1. URL无效或Pen不是公开状态')
        print('  2. 未成功登录CodePen')
        print('  3. 网络连接问题')
        print('  4. 查看生成的debug_*.png文件')

if __name__ == "__main__":
    download()
