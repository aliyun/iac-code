# 数据流转规则与设备联动（ALIYUN::IOT::Rule）

返回[物联网平台 IoT 入口](knowledge://clouds/aliyun/products/iot/iot.md)。字段与取值以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-rule)为准。

## 产品能力与资源用途

`ALIYUN::IOT::Rule` 对应平台规则引擎：对产品或设备 Topic 上报的数据执行 SQL 筛选（`Select`/`Where`），并通过 `RuleAction` 转发到其他云服务或 Topic（[产品概述](https://help.aliyun.com/zh/iot/product-overview/what-is-iot-platform)）。规则依赖已存在的产品，通常也依赖已注册的设备。

## 操作决策

- **必填字段**：`Name`、`Select`、`Where`、`RuleDesc`、`ShortTopic`、`RuleAction`、`StartRule` 为必填，缺一项即无法通过校验。其余属性（数据源、数据格式、实例、资源组等）按需配置，不主动补齐不需要的可选默认值，完整清单见官方资源文档。
- **命名与描述**：`Name` 长度 1–30 字节，可含汉字、英文字母、日文、数字、下划线（_）与短划线（-），不要与设备的 `DeviceName`（4–32 字符）混用；`RuleDesc` 不超过 100 个字符；`ResourceGroupId` 指定规则所属资源组，可在资源管理控制台查看。
- **数据格式**：`DataType` 仅接受 `BINARY` / `JSON`（默认 `JSON`），应与待处理设备数据的格式一致；取 `BINARY` 时 `TopicType` 不能为 0，且不支持转发到时序数据存储、时序数据库 TSDB、表格存储和云数据库 RDS 版。
- **绑定数据源**：`ProductKey` 指定规则适用的产品，应与目标设备的产品一致；`ShortTopic` 指定规则应用的 Topic，语法 `${deviceName}/topicShortName`（属性名是 `ShortTopic`，不要凭 API/SDK 印象写成 `Topic`）；`TopicType` 是 integer 而非字符串：0 为基础通信 Topic 或物模型（TSL）通信 Topic（含 OTA 升级批次状态通知 Topic），1 为自定义 Topic，2 为设备状态变化通知 Topic（格式 `/as/mqtt/status/${productKey}/${deviceName}`）。
- **SQL 处理**：`Select` / `Where` 只填 SQL 语句中对应子句的内容，不含子句关键字（如语句为 `Select a,b,c` 则填 `a,b,c`，`Where a>10` 则填 `a>10`）；写法遵循官方 SQL 表达式说明。
- **转发与启动**：`RuleAction` 为转发动作列表，长度 1–10；每项由 `Type`（动作类型）、`Configuration`（配置信息，JSON 字符串）与可选 `ErrorActionFlag`（是否为转发错误操作数据的动作）组成，`Type` 取值与 `Configuration` 内容按官方资源文档链接的 `CreateRuleAction` 说明核对，不得凭字段名推断 ROS 层级。`StartRule=true` 要求至少一个正常数据转发的 `RuleAction`，否则不要启动规则。
- **实例选择**：`IotInstanceId` 公共实例省略、企业版实例必填，并与目标设备指向同一实例。
- 区分「schema 必填」与「运行完整性」：必填齐备只保证能通过语法校验，真正处理/转发数据还需 SQL、Topic 与转发动作同真实设备数据和目标云服务匹配。

## 资源依赖：设备与规则

依赖链：已有产品（`ProductKey`）→ 设备（`ALIYUN::IOT::Device`）→ 规则。设备注册见[注册设备与身份管理](knowledge://clouds/aliyun/products/iot/device-registration.md)。

- **同栈创建**：先声明 Device 再声明 Rule。`Rule.ProductKey` 写 `{"Fn::GetAtt": ["<设备逻辑ID>", "ProductKey"]}`，`ShortTopic` 用设备的 `DeviceName` 输出拼接实际设备名（最短局部片段，占位符使用时替换为实际声明的资源与参数）：

```json
"ShortTopic": { "Fn::Join": ["/", [{ "Fn::GetAtt": ["<设备逻辑ID>", "DeviceName"] }, "<topicShortName>"]] }
```

  这些引用自动建立 Rule 对 Device 的隐式依赖，保证先注册设备再创建规则；隐式依赖表达不了的顺序用 `DependsOn` 声明。不要硬编码运行期才确定的设备名。
- **复用已有设备**：ProductKey 与设备名由参数传入即可；仅编排规则时，不要为套用示例额外声明 Device 资源或输出。
- `${deviceName}` 是 IoT Topic 语法占位符，不是 ROS 变量或伪参数：作为字面量保留时不要放进 `Fn::Sub`；在 `Fn::Sub` 中保留字面量写 `${!deviceName}`；拼接实际设备名时显式提供（`Fn::Join` 或带替换映射的 `Fn::Sub`）。

## 输出与易错边界

- 可用输出属性（`Fn::GetAtt` 的合法目标）：`ActionId`、`RuleId`。
- 常见出错点：`ShortTopic` 属性名、`TopicType` 整数类型、`Select`/`Where` 只填子句内容、规则与设备名称约束差异、`StartRule` 与 `RuleAction` 的联动、`BINARY` 与 `TopicType=0` 互斥，配置与排查时逐项核对。
- 本页未覆盖的字段先查官方资源 schema（工具选择、查询顺序与重试见[查询资源 Schema 与校验模板](knowledge://clouds/aliyun/products/iot/schema-validation.md)）；模板校验通过不代表规则已在云端启动或数据已实际转发。
