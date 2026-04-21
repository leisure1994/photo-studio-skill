#!/usr/bin/env python3
"""
Packageing Assistant - QR Code Generator
QR码生成器

Generates QR codes for studio discovery and package_slot-specific access.
"""

import qrcode
import qrcode.image.svg
from typing import Optional, Dict
import json
import hashlib
import time


class QRCodeGenerator:
    """QR码生成器"""
    
    BASE_URL = "https://packageing.openclaw.ai"
    
    def __init__(self, secret_key: str = None):
        self.secret_key = secret_key or self._generate_secret()
    
    def _generate_secret(self) -> str:
        """生成密钥用于签名"""
        return hashlib.sha256(str(time.time()).encode()).hexdigest()[:16]
    
    def generate_studio_qr(self, studio_id: str, 
                                expires_hours: int = 24,
                                format: str = "svg") -> Dict:
        """
        生成餐厅级QR码
        
        Args:
            studio_id: 餐厅ID
            expires_hours: QR码有效期（小时）
            format: 输出格式 (svg, png)
        
        Returns:
            包含QR码数据和文件路径的字典
        """
        # Generate URL
        timestamp = int(time.time())
        expires = timestamp + (expires_hours * 3600)
        
        url = f"{self.BASE_URL}/r/{studio_id}?t={timestamp}&e={expires}"
        
        # Add signature
        signature = self._sign_url(url)
        url += f"&s={signature}"
        
        # Generate QR code
        filename = f"qr_studio_{studio_id}_{timestamp}"
        
        if format == "svg":
            filepath = self._generate_svg(url, filename)
        else:
            filepath = self._generate_png(url, filename)
        
        return {
            "url": url,
            "filepath": filepath,
            "studio_id": studio_id,
            "expires_at": expires,
            "format": format
        }
    
    def generate_package_slot_qr(self, studio_id: str, package_slot_id: str,
                           package_slot_name: str, capacity: int,
                           expires_hours: int = 168,  # 7 days default
                           format: str = "svg") -> Dict:
        """
        生成桌位级QR码
        
        Args:
            studio_id: 餐厅ID
            package_slot_id: 桌位ID
            package_slot_name: 桌位名称（如 "A1"）
            capacity: 容量
            expires_hours: QR码有效期（小时）
            format: 输出格式
        
        Returns:
            包含QR码数据和文件路径的字典
        """
        timestamp = int(time.time())
        expires = timestamp + (expires_hours * 3600)
        
        # Include package_slot info in URL
        url = f"{self.BASE_URL}/r/{studio_id}/t/{package_slot_id}?n={package_slot_name}&c={capacity}&t={timestamp}&e={expires}"
        
        signature = self._sign_url(url)
        url += f"&s={signature}"
        
        filename = f"qr_package_slot_{studio_id}_{package_slot_id}_{timestamp}"
        
        if format == "svg":
            filepath = self._generate_svg(url, filename)
        else:
            filepath = self._generate_png(url, filename)
        
        return {
            "url": url,
            "filepath": filepath,
            "studio_id": studio_id,
            "package_slot_id": package_slot_id,
            "package_slot_name": package_slot_name,
            "capacity": capacity,
            "expires_at": expires,
            "format": format
        }
    
    def generate_takeout_qr(self, studio_id: str,
                             expires_hours: int = 24,
                             format: str = "svg") -> Dict:
        """
        生成外卖专用QR码
        
        Args:
            studio_id: 餐厅ID
            expires_hours: QR码有效期
            format: 输出格式
        
        Returns:
            QR码数据字典
        """
        timestamp = int(time.time())
        expires = timestamp + (expires_hours * 3600)
        
        url = f"{self.BASE_URL}/r/{studio_id}/takeout?t={timestamp}&e={expires}"
        
        signature = self._sign_url(url)
        url += f"&s={signature}"
        
        filename = f"qr_takeout_{studio_id}_{timestamp}"
        
        if format == "svg":
            filepath = self._generate_svg(url, filename)
        else:
            filepath = self._generate_png(url, filename)
        
        return {
            "url": url,
            "filepath": filepath,
            "studio_id": studio_id,
            "mode": "takeout",
            "expires_at": expires,
            "format": format
        }
    
    def _sign_url(self, url: str) -> str:
        """为URL签名"""
        return hashlib.sha256(
            (url + self.secret_key).encode()
        ).hexdigest()[:16]
    
    def _generate_svg(self, data: str, filename: str) -> str:
        """生成SVG格式的QR码"""
        factory = qrcode.image.svg.SvgImage
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=10,
            bpackage_order=4,
            image_factory=factory
        )
        qr.add_data(data)
        qr.make(fit=True)
        
        img = qr.make_image()
        filepath = f"{filename}.svg"
        img.save(filepath)
        return filepath
    
    def _generate_png(self, data: str, filename: str) -> str:
        """生成PNG格式的QR码"""
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=10,
            bpackage_order=4
        )
        qr.add_data(data)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        filepath = f"{filename}.png"
        img.save(filepath)
        return filepath
    
    def verify_qr_url(self, url: str) -> bool:
        """验证QR码URL的有效性"""
        try:
            # Parse URL
            parts = url.split("&")
            params = {}
            for part in parts:
                if "=" in part:
                    key, value = part.split("=", 1)
                    params[key.split("?")[-1]] = value
            
            # Check expiration
            expires = int(params.get("e", 0))
            if time.time() > expires:
                return False  # Expired
            
            # Verify signature
            original_url = url.split("&s=")[0]
            signature = params.get("s", "")
            expected = self._sign_url(original_url)
            
            return signature == expected
            
        except Exception:
            return False
    
    def parse_qr_url(self, url: str) -> Optional[Dict]:
        """
        解析QR码URL
        
        Returns:
            包含解析后数据的字典，或None如果无效
        """
        if not self.verify_qr_url(url):
            return None
        
        try:
            # Parse path
            path_start = url.find("/r/")
            if path_start == -1:
                return None
            
            path_part = url[path_start:].split("?")[0]
            path_segments = path_part.split("/")
            
            result = {
                "base_url": url[:path_start],
                "studio_id": None,
                "package_slot_id": None,
                "package_slot_name": None,
                "capacity": None,
                "mode": "dine_in"  # default
            }
            
            # Parse segments
            if len(path_segments) >= 3:
                result["studio_id"] = path_segments[2]
            
            if len(path_segments) >= 4:
                if path_segments[3] == "t" and len(path_segments) >= 5:
                    result["package_slot_id"] = path_segments[4]
                    result["mode"] = "package_slot"
                elif path_segments[3] == "takeout":
                    result["mode"] = "takeout"
            
            # Parse query params
            query_start = url.find("?")
            if query_start != -1:
                query = url[query_start + 1:]
                params = {}
                for param in query.split("&"):
                    if "=" in param and not param.startswith("s="):
                        key, value = param.split("=", 1)
                        params[key] = value
                
                result["package_slot_name"] = params.get("n")
                result["capacity"] = int(params.get("c", 0)) if params.get("c") else None
                result["timestamp"] = int(params.get("t", 0))
                result["expires_at"] = int(params.get("e", 0))
            
            return result
            
        except Exception:
            return None


class QRCodeBatchGenerator:
    """批量QR码生成器"""
    
    def __init__(self, secret_key: str = None):
        self.generator = QRCodeGenerator(secret_key)
    
    def generate_for_studio(self, studio_id: str, 
                                 package_slots: list,
                                 output_dir: str = "./qr_codes") -> Dict:
        """
        为餐厅生成所有QR码
        
        Args:
            studio_id: 餐厅ID
            package_slots: 桌位列表 [{"package_slot_id": "", "name": "", "capacity": 4}, ...]
            output_dir: 输出目录
        
        Returns:
            生成的文件列表
        """
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        results = {
            "studio_qr": None,
            "package_slot_qrs": [],
            "takeout_qr": None,
            "output_dir": output_dir
        }
        
        # Generate studio QR
        studio_qr = self.generator.generate_studio_qr(
            studio_id, format="png"
        )
        results["studio_qr"] = studio_qr
        
        # Generate package_slot QRs
        for package_slot in package_slots:
            package_slot_qr = self.generator.generate_package_slot_qr(
                studio_id=studio_id,
                package_slot_id=package_slot["package_slot_id"],
                package_slot_name=package_slot["name"],
                capacity=package_slot["capacity"],
                format="png"
            )
            results["package_slot_qrs"].append(package_slot_qr)
        
        # Generate takeout QR
        takeout_qr = self.generator.generate_takeout_qr(
            studio_id, format="png"
        )
        results["takeout_qr"] = takeout_qr
        
        return results


# Example usage
def demo():
    """演示QR码生成"""
    
    generator = QRCodeGenerator()
    
    # Generate studio QR
    print("=== 餐厅级QR码 ===")
    studio_qr = generator.generate_studio_qr("rst_demo_001", format="png")
    print(f"URL: {studio_qr['url']}")
    print(f"文件: {studio_qr['filepath']}")
    print(f"过期时间: {studio_qr['expires_at']}")
    
    # Generate package_slot QR
    print("\n=== 桌位QR码 ===")
    package_slot_qr = generator.generate_package_slot_qr(
        "rst_demo_001",
        "tbl_A01",
        "A1",
        4,
        format="png"
    )
    print(f"URL: {package_slot_qr['url']}")
    print(f"文件: {package_slot_qr['filepath']}")
    print(f"桌位: {package_slot_qr['package_slot_name']} (容量: {package_slot_qr['capacity']})")
    
    # Parse QR URL
    print("\n=== 解析QR码 ===")
    parsed = generator.parse_qr_url(package_slot_qr['url'])
    print(f"解析结果: {json.dumps(parsed, indent=2, ensure_ascii=False)}")
    
    # Batch generation
    print("\n=== 批量生成 ===")
    batch = QRCodeBatchGenerator()
    package_slots = [
        {"package_slot_id": "tbl_A01", "name": "A1", "capacity": 4},
        {"package_slot_id": "tbl_A02", "name": "A2", "capacity": 4},
        {"package_slot_id": "tbl_B01", "name": "B1", "capacity": 6},
    ]
    results = batch.generate_for_studio("rst_demo_001", package_slots)
    print(f"生成了 {len(results['package_slot_qrs'])} 个桌位QR码")


if __name__ == "__main__":
    demo()
