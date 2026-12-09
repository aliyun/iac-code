# 注册设备与身份管理（ALIYUN::IOT::Device）

返回[物联网平台 IoT 入口](knowledge://clouds/aliyun/products/iot/iot.md)。字段与取值以官方资源文档为准（[中文站](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)、[国际站](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-iot-device)）。

## 产品能力与资源用途

`ALIYUN::IOT::Device` 在已有产品下注册一台设备，使设备获得平台身份，用于安全接入、数据采集上云与后续规则处理；本资源不创建产品，产品须预先存在。接入后的通信、物模型与运维能力由平台提供（[产品概述](https://help.aliyun.com/zh/iot/product-overview/what-is-iot-platform)）。

## 操作决策

- **产品来源**：`ProductKey` 是唯一 schema 必填属性，指向已存在的产品，全局唯一，可在物联网平台控制台查看或调用 `QueryProductList` 核对。复用已有产品时由调用方参数经 `Ref` 传入；同栈创建产品时先查产品资源的官方 GetResourceType schema，再引用其输出建立依赖，不要硬编码运行期才确定的值。
- **实例归属**：`IotInstanceId` 条件必填——实例有 ID（如自购/企业版实例）时必填，公共实例可省略；不要当作无条件必填，也不要一律省略。实例 ID 在控制台概览页查看，与同栈 `ALIYUN::IOT::Rule` 保持同一实例。
- **设备命名**：`DeviceName` 可选，4–32 个字符，可含字母、数字与 - _ @ : 等特殊字符（完整字符集见官方文档）；不指定时系统随机生成设备名。同栈规则联动或设备端需要固定名称时，显式指定或引用 `DeviceName` 输出，不要依赖随机名。`Nickname` 为可选别名，4–64 个字符，可含汉字、英文大小写字母、数字、下划线（_），汉字按 2 个字符计；不指定时系统不生成别名（与 `DeviceName` 的随机生成行为不同）。两者约束不同，也不要与规则的 `Name`（1–30 字节）混用。
- **LoRaWAN 接入**：创建 LoRaWAN 设备时 `DevEui` 与 `PinCode` 均必填，成对由调用方参数传入；`PinCode` 用于校验 DevEUI 的合法性。普通设备不需要这两个属性。
- **属性边界**：官方语法块中本资源仅有 `DevEui`、`DeviceName`、`IotInstanceId`、`Nickname`、`PinCode`、`ProductKey` 六个属性；`LoraNodeType` 只出现在 `PinCode` 的官方描述里，不是本资源的 ROS 属性，不要写入 Properties。
- **按需配置**：只写必填、条件必填与明确需要的属性，不主动补齐可选默认值；需要固定声明的模式或规格即使等于服务默认值也显式写入，避免依赖隐式默认。

最短局部片段（占位符仅示意结构，使用时替换为实际声明的资源与参数名）：

```json
"<设备逻辑ID>": {
  "Type": "ALIYUN::IOT::Device",
  "Properties": {
    "ProductKey": { "Ref": "<产品Key参数名>" },
    "DeviceName": { "Ref": "<设备名参数名>" }
  }
}
```

## 输出与引用

`Fn::GetAtt` 合法输出属性：`DeviceName`、`DeviceSecret`、`IotId`、`IotInstanceId`、`IpAddress`、`NickName`、`NodeType`、`ProductKey`、`ProductName`。

- `IotId` 是平台颁发的设备唯一标识，常作为 Outputs 或下游引用目标，取法 `{"Fn::GetAtt": ["<设备逻辑ID>", "IotId"]}`。
- 大小写易错：输入属性是 `Nickname`，输出属性是 `NickName`（N 大写）；`Fn::GetAtt` 必须使用输出清单中的名字。
- `DeviceSecret` 是设备密钥，属敏感凭据，避免在 Outputs 中不必要地暴露。

## 资源依赖与易错边界

- `ProductKey`、`DeviceName` 输出可供同栈规则拼接数据源，并自动建立规则对设备的隐式依赖，见[数据流转规则与设备联动](knowledge://clouds/aliyun/products/iot/rule-forwarding.md)。
- 仅 `ProductKey` 即满足 schema 必填；设备能否真正接入还取决于产品与实例的真实状态，模板校验不验证这一点。设备注册成功也不等于设备在线，设备端接入与物模型配置属平台侧操作，见产品文档。
- 本页未覆盖的字段先查官方资源 schema（工具选择、查询顺序与重试见[查询资源 Schema 与校验模板](knowledge://clouds/aliyun/products/iot/schema-validation.md)），无法确认时如实说明，不写入未验证的属性值。
