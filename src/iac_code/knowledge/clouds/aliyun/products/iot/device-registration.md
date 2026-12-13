# IoT 设备注册与凭据

本文说明何时创建 `ALIYUN::IOT::Device`、它依赖什么、哪些字段会改变注册结果，以及如何处理输出和设备凭据。返回[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)。

## 何时创建或复用设备

- 需要由 ROS 栈创建、替换或删除设备，或后续需要用 `Fn::GetAtt` 引用 `IotId`、`DeviceName`、`ProductKey` 等输出时，声明 Device。
- 调用方已给出可用的设备标识且不要求栈管理设备生命周期时，直接复用该设备；不要为了补齐资源关系再创建同用途设备。
- Device 只负责在已有产品下注册设备，不创建产品，也不创建规则。仅需要转发规则且产品、实例、Topic 已明确时，不需要额外声明 Device。

## 产品与实例前提

- `Properties.ProductKey` 必填，指向已存在产品。可在物联网平台控制台查看，或调用[QueryProductList](https://help.aliyun.com/zh/iot/developer-reference/api-f8df77)查询当前账号下产品列表；该 API 返回的 `ProductInfo` 列表包含 `ProductKey`、`ProductName` 等标识。
- `Properties.IotInstanceId` 在 ROS schema 中可选。公共实例不指定；使用有实例 ID 的实例（例如企业版或已购实例）时填写该 ID，并保证同栈 IoT 资源指向同一实例。完整实例条件以[官方 Device 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)为准。
- 注册地域受支持范围限制。官方 Device 资源页列出的可注册地域包括中国（上海）、新加坡、日本（东京）、德国（法兰克福）、美国（硅谷）、美国（弗吉尼亚）；地域可用性以[官方 Device 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device)为准。
- 产品选择会决定设备归属、Topic 与规则作用范围。跨栈传递产品时，优先把 `ProductKey` 和实例标识作为输入参数；同栈已有 Device 时才引用其输出。

## 字段边界

- `DeviceName` 可选。省略时系统随机生成；指定时长度为 4–32 个字符，可包含英文字母、数字以及 `.`、`-`、`_`、`@`、`:`。`DeviceName` 常与 `ProductKey` 共同标识设备。
- `Nickname` 可选。指定时长度为 4–64 个字符，可包含汉字、大小写英文字母、数字和下划线（`_`），一个汉字占 2 个字符；省略时系统不生成备注名称。
- 创建 LoRaWAN 设备时，`DevEui` 与 `PinCode` 必须指定；`PinCode` 用于校验 `DevEui` 的合法性。普通设备不要为了补齐字段而写入这两个属性。
- 未在本页列出的部署模式或字段条件，先核对官方 Device schema，不要从 API、SDK 或相似产品字段推断 ROS 层级。

## 可修改范围

- 官方属性表中 Device 各属性的“允许更新”均为否：没有可原地更新的属性，改动属性解析值等于重新注册设备。迁移时的保留清单与逐字段引用影响见[设备配置迁移与既有配置保护](knowledge://clouds/aliyun/products/iot/device-config-migration.md)。

## 输出与凭据处理

`Fn::GetAtt` 可用输出为：`DeviceName`、`DeviceSecret`、`IotId`、`IotInstanceId`、`IpAddress`、`NickName`、`NodeType`、`ProductKey`、`ProductName`。

- 输入属性拼写为 `Nickname`，输出属性拼写为 `NickName`；引用输出时必须保留大小写差异。
- `IotId` 是平台颁发的设备唯一标识，常用于跨资源或业务侧引用。
- `DeviceSecret` 是敏感设备凭据。除非业务明确要求，不要放入 `Outputs`，也不要在模板、日志或知识库中记录真实值。
- 只暴露业务需要的输出；不要因为本页列出了官方输出清单而主动添加输出。

## 易错点

- 把 `ProductKey` 当作待创建产品的名称，或从 Device 资源推断产品创建写法。Device 依赖已有产品。
- 公共实例与非公共实例的实例字段条件不同；不要一律省略，也不要把 `IotInstanceId` 当作无条件必填。
- 混用 `Nickname` 与 `NickName`，导致 `Fn::GetAtt` 属性不在官方输出清单内。
- 为了“字段完整”给普通设备补 LoRaWAN 条件字段，或创建 LoRaWAN 设备时遗漏 `DevEui`／`PinCode`。

## 官方依据

- [ALIYUN::IOT::Device 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)
- [QueryProductList API](https://help.aliyun.com/zh/iot/developer-reference/api-f8df77)
- [物联网平台产品概述](https://help.aliyun.com/zh/iot/product-overview/what-is-iot-platform)
