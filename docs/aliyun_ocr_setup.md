# 阿里云OCR服务配置说明

## 🔧 使用AccessKey方式配置

### 1. 获取AccessKey和AccessKey Secret

1. **登录阿里云控制台**
   - 访问 https://ecs.console.aliyun.com
   - 登录你的阿里云账号

2. **创建AccessKey**
   - 点击右上角头像 → 访问控制
   - 进入RAM控制台
   - 用户 → 创建用户（或使用现有用户）
   - 为用户添加权限：`AliyunOCRFullAccess`

3. **获取AccessKey信息**
   - 在用户详情页面创建AccessKey
   - 记录下 `AccessKey ID` 和 `AccessKey Secret`

### 2. 开通OCR服务

1. **开通服务**
   - 访问阿里云OCR产品页面
   - 开通"通用文字识别"服务
   - 选择合适的套餐（按量付费/资源包）

2. **确认权限**
   - 确保你的AccessKey具有OCR服务调用权限

### 3. 配置文件设置

在 `config/config.ini` 文件中配置：

```ini
[aliyun_ocr]
access_key_id = 你的AccessKey ID
access_key_secret = 你的AccessKey Secret
```

### 4. 服务特点

- **✅ 标准API** - 使用阿里云标准API调用方式
- **✅ 安全认证** - AccessKey方式更安全，支持权限控制
- **✅ 完整功能** - 支持所有阿里云OCR服务功能
- **✅ 费用透明** - 直接在阿里云账单中查看费用

### 5. 注意事项

⚠️ **安全提醒**：
- 不要将AccessKey信息提交到公共代码仓库
- 定期轮换AccessKey
- 为AccessKey设置最小权限原则

⚠️ **费用控制**：
- 项目已集成调用次数统计和预警功能
- 建议设置费用预算和监控

⚠️ **调用限制**：
- 注意API的QPS限制
- 大批量处理时考虑并发控制

## 🔄 从AppCode迁移

如果你之前使用AppCode方式，现在已经升级为AccessKey方式：

1. **更新配置** - 将config.ini中的`appcode`改为`access_key_id`和`access_key_secret`
2. **获取AccessKey** - 按照上述步骤获取AccessKey信息
3. **测试功能** - 确保OCR识别功能正常工作

## 📝 API说明

当前使用的阿里云OCR API：
- **服务**: 通用文字识别
- **版本**: 2019-12-30
- **区域**: cn-shanghai
- **认证**: AccessKey签名方式