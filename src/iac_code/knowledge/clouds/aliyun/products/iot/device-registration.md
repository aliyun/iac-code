# 注册设备与身份管理（ALIYUN::IOT::Device）

返回[物联网平台 IoT 入口](knowledge://clouds/aliyun/products/iot/iot.md)。字段与取值以官方资源文档为准（[中文站](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)、[国际站](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-iot-device)）。

## 产品能力与资源用途

`ALIYUN::IOT::Device` 在已有产品下注册一台设备，使设备获得平台身份，用于安全接入、数据采集上云与后续规则处理；本资源不创建产品，产品须预先存在。接入后的通信、物模型与运维能力由平台提供（[产品概述](https://help.aliyun.com/zh/iot/product-overview/what-is-iot-platform)）。

## 何时采用与地域限制

- **由栈新建设备身份时采用**：需要平台颁发 `IotId`、`DeviceSecret`，并把设备身份交给下游（设备端接入配置、规则数据源、业务系统）时声明本资源。
- **只读查询不要声明本资源**：官方定义中本类型「用于注册设备」，声明即新建一台设备（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device)）。只想读取已有设备信息时改用对应的只读查询资源或平台 API；必填属性与返回属性按具体资源分别核对，不要把本资源的输入属性或输出清单套用到其他类型上，查证入口见[查询资源 Schema 与校验模板](knowledge://clouds/aliyun/products/iot/schema-validation.md)。
- **地域可用性**：官方资源文档列出的可注册设备地域为中国（上海）、新加坡、日本（东京）、德国（法兰克福）、美国（硅谷）、美国（弗吉尼亚）（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device)）。这是部署地域的可用性限制，不是资源属性，不要写入 `Properties`；部署地域不在列表内时不要假定本资源可用，先核对官方页面当前的地域列表，再决定调整部署地域或改用其他接入方案。列表可能随产品变化，以官方页面当前内容为准，不推断其他地域是否支持。

## 操作决策

- **产品来源**：`ProductKey` 是唯一 schema 必填属性，指向已存在的产品，全局唯一，可在物联网平台控制台查看或调用 `QueryProductList` 核对。复用已有产品时由调用方参数经 `Ref` 传入；同栈创建产品时先查产品资源的官方 GetResourceType schema，再引用其输出建立依赖，不要硬编码运行期才确定的值。
- **实例归属**：`IotInstanceId` 条件必填——实例有 ID（如自购/企业版实例）时必填，公共实例可省略；不要当作无条件必填，也不要一律省略。实例 ID 在控制台概览页查看，与同栈 `ALIYUN::IOT::Rule` 保持同一实例。
- **设备命名**：`DeviceName` 可选，4–32 个字符，可含字母、数字与特殊字符 `-._@:`（完整约束见官方文档）；不指定时系统随机生成设备名。`DeviceName` 通常与 `ProductKey` 组合用作设备标识。同栈规则联动或设备端需要固定名称时，显式指定或引用 `DeviceName` 输出，不要依赖随机名。`Nickname` 为可选别名，4–64 个字符，可含汉字、英文大小写字母、数字、下划线（_），汉字按 2 个字符计；不指定时系统不生成别名（与 `DeviceName` 的随机生成行为不同）。两者约束不同，也不要与规则的 `Name`（1–30 字节）混用。
- **LoRaWAN 接入**：创建 LoRaWAN 设备时 `DevEui` 与 `PinCode` 均必填，成对由调用方参数传入；`PinCode` 用于校验 DevEUI 的合法性。普通设备不需要这两个属性。
- **属性边界**：官方语法块中本资源仅有 `DevEui`、`DeviceName`、`IotInstanceId`、`Nickname`、`PinCode`、`ProductKey` 六个属性；`LoraNodeType` 只出现在 `PinCode` 的官方描述里，不是本资源的 ROS 属性，不要写入 Properties。
- **属性键与参数名**：`Properties` 键固定用本资源 schema 属性原名；参数名由调用方明确绑定或统一命名约定决定，属性清单本身不指定参数名。调用方仅列出要传入的属性名（无论必填还是可选）不构成对参数名的明确绑定，只有明确给出参数名或绑定关系时才算；同一约定覆盖其余全部参数，避免部分按约定、其余沿用属性原名。属性原名的大小写以官方属性表为准（`DevEui`、`PinCode`、`IotInstanceId`、`Nickname`），不要按 API/SDK 印象改写。参数命名约定属调用方/模板层规则，不是 IOT 产品事实：按调用方给出的约定执行即可，不必为查找命名约定去检索其他产品页面或全站搜索。每个 `Ref` 指向实际声明的参数，改名后核对全部引用点。
- **参数必填性与最小字段**：设备的外部输入参数「必填且无默认值」由「不声明 `Default`」表达——没有 `Default` 的参数在创建资源栈时必须传值，选填参数才给默认值（共享[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)）。不要为「补强」必填语义额外添加 `Required` 这类参数级字段；调用方明确限定只用其点名字段时，参数定义只保留被点名的字段，`Required`、`Description` 等未点名字段不主动补齐，调用方点名时再写。这是模板层写法约定，不是 IOT 产品事实；参数级字段的完整语法与支持范围以官方 ROS 模板参数说明为准，需要时按[查询资源 Schema 与校验模板](knowledge://clouds/aliyun/products/iot/schema-validation.md)的路径查证。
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

## 注册后的变更边界

官方属性表中 `DeviceName`、`IotInstanceId`、`ProductKey`、`PinCode`、`DevEui`、`Nickname` 六项的「允许更新」均为「否」（[ALIYUN::IOT::Device 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)）。首次注册前应确认产品、实例、设备名与备注名、LoRaWAN 成对信息，并把「日后可能改名或换归属」当作注册前的设计输入。注册后出现改设备名或备注名、更换所属产品或实例的诉求时，不能按原地更新设计，只改模板中对应 `Properties` 不会原地生效；变更 `DevEui`、`PinCode` 同样受此限制。

- **替代规划**：另行规划新注册或替换，先按目标产品、实例与接入方式核对注册条件，再安排设备身份、接入凭据与下游引用的切换。
- **影响核对**：逐项检查 `IotId`、`DeviceName`、`ProductKey`、`IotInstanceId` 等输出及其消费方；`ProductKey` 与 `DeviceName` 组合用作设备标识，换产品或改设备名都会改变该组合，需同步核对设备端使用的产品、设备名与 `DeviceSecret`、规则的产品与 `ShortTopic` 绑定、同实例约束是否需要调整；规则联动见[数据流转规则与设备联动](knowledge://clouds/aliyun/products/iot/rule-forwarding.md)。
- **不承诺未核实的结果**：「不允许更新」不等于 ROS 必然自动替换，也不代表旧设备删除、数据迁移或业务无损切换，不要假设替换会沿用原 `IotId` 或 `DeviceSecret`。该结论仅限 ROS 资源属性更新；云端控制台或管理 API 能否改名、迁移须另查[物联网平台产品文档](https://help.aliyun.com/zh/iot/)，无法确认时如实说明。

## 输出与引用

`Fn::GetAtt` 合法输出属性：`DeviceName`、`DeviceSecret`、`IotId`、`IotInstanceId`、`IpAddress`、`NickName`、`NodeType`、`ProductKey`、`ProductName`。

- `IotId` 是平台颁发的设备唯一标识，常作为 Outputs 或下游引用目标，取法 `{"Fn::GetAtt": ["<设备逻辑ID>", "IotId"]}`。读取具体输出属性用 `Fn::GetAtt` 并按输出清单拼写；`Ref` 指向资源本身，不等同于读取 `IotId` 等某个输出属性。
- 大小写易错：输入属性是 `Nickname`，输出属性是 `NickName`（N 大写）；`Fn::GetAtt` 必须使用输出清单中的名字。
- `DeviceSecret` 是设备密钥，属敏感凭据，避免在 Outputs 中不必要地暴露。

## 资源依赖与易错边界

- `ProductKey`、`DeviceName` 输出可供同栈规则拼接数据源，并自动建立规则对设备的隐式依赖，见[数据流转规则与设备联动](knowledge://clouds/aliyun/products/iot/rule-forwarding.md)。
- 仅 `ProductKey` 即满足 schema 必填；设备能否真正接入还取决于产品与实例的真实状态，模板校验不验证这一点。设备注册成功也不等于设备在线，设备端接入与物模型配置属平台侧操作，见产品文档。
- 本页未覆盖的字段先查官方资源 schema（工具选择、查询顺序与重试见[查询资源 Schema 与校验模板](knowledge://clouds/aliyun/products/iot/schema-validation.md)），无法确认时如实说明，不写入未验证的属性值。
