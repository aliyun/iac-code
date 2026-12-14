# 物联网平台 IoT（ALIYUN::IOT）产品指南

物联网平台用于设备接入、设备管理、数据安全通信、消息订阅、消息转发和数据服务，支持设备数据上云与云端指令下发（[官方产品概述](https://help.aliyun.com/zh/iot/product-overview/what-is-iot-platform)）。ROS 模板中常用 `ALIYUN::IOT::Device` 注册设备，用 `ALIYUN::IOT::Rule` 为指定产品或设备 Topic 创建数据处理与转发规则。

## 核心选型

- 需要栈管理设备生命周期，或获取 `IotId`、`DeviceName`、`ProductKey` 等输出时，声明 `ALIYUN::IOT::Device`。设备已存在且只需引用时，复用调用方提供的标识，不重复创建同用途资源。
- 需要对设备 Topic 上报的数据执行 SQL 处理或转发到其他云产品时，声明 `ALIYUN::IOT::Rule`。仅注册设备时不额外创建规则；仅创建规则时不额外创建设备，除非需要引用设备输出。
- 产品通常跨栈复用，由调用方提供 `ProductKey` / `IotInstanceId`。确需同栈创建产品时，使用官方产品资源并核对其 schema，不要从 Device 或 Rule 字段推断产品创建写法。
- 其他 `ALIYUN::IOT::*` 资源使用前先核对官方资源 schema。

## 关键约束

### `ALIYUN::IOT::Device`

- 设备注册仅在官方限定的六个地域可用；部署前核对栈地域，不在清单内时改选支持地域或改为引用既有设备。地域清单与排查顺序见[设备注册地域核对与故障排查](knowledge://clouds/aliyun/products/iot/device-registration-troubleshooting.md)。
- `Properties.ProductKey` 必填，指向已存在产品；Device 不创建产品。可在物联网平台控制台查看，或调用 `QueryProductList` 查询当前账号下产品。
- `Properties.DeviceName` 可选，省略时系统随机生成设备名；指定时为 4–32 个字符，常见示例包含英文字母、数字、`-`、`_`、`@`、`.`、`:`。完整字符集以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)为准。
- `Properties.Nickname` 可选，4–64 个字符，可包含汉字、英文字母、数字、下划线（`_`），汉字占 2 个字符。
- `Properties.IotInstanceId` 条件字段：公共实例不指定此参数；非公共实例需传实例 ID，并在同栈设备与规则间保持同一实例。
- 创建 LoRaWAN 设备时，`Properties.DevEui` 与 `Properties.PinCode` 均必填；普通设备不要为了“补齐字段”写入这两个条件属性。
- `Fn::GetAtt` 可用输出：`DeviceName`、`DeviceSecret`、`IotId`、`IotInstanceId`、`IpAddress`、`NickName`、`NodeType`、`ProductKey`、`ProductName`。输入属性 `Nickname` 与输出属性 `NickName` 大小写不同；`DeviceSecret` 为敏感设备密钥，除非明确要求，不要暴露到 `Outputs`。

### `ALIYUN::IOT::Rule`

- `Properties.Name` 必填，1–30 个字节，可包含汉字、英文字母、日文、数字、下划线（`_`）和短划线（`-`）；完整约束见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-rule#concept-2009055)。
- `Properties.TopicType` 为整型：`0` 表示基础通信 Topic 或物模型通信 Topic，`1` 表示自定义 Topic，`2` 表示设备状态变化通知 Topic，格式为 `/as/mqtt/status/${productKey}/${deviceName}`。
- `Properties.ShortTopic` 采用 `${deviceName}/topicShortName`。`${deviceName}` 是 IoT Topic 占位符，不是 ROS 变量或伪参数；`+` 可替换 `${deviceName}` 表示产品下所有设备，自定义 Topic 还可按官方规则使用 `#`。
- `Properties.DataType` 默认 `JSON`，可选 `BINARY`，应与待处理设备数据格式一致。指定 `BINARY` 时，`TopicType` 不能为 `0`，且不支持转发到实例内时序数据存储、时序数据库、表格存储或云数据库 RDS 版。
- `Properties.Select` / `Properties.Where` 只填写关键字后的内容：SQL 为 `Select a,b,c` 时填 `a,b,c`；`Where a>10` 时填 `a>10`。完整表达式写法见官方 SQL 表达式说明。
- `Properties.RuleAction` 设置时长度为 1–10。列表项包含 `Type` 与 `Configuration`，`Configuration` 为 JSON 字符串；可包含 `ErrorActionFlag` 标记错误数据转发。动作类型与配置结构以[官方 RuleAction 说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-ruleaction)为准。
- `Properties.StartRule` 设为 `true` 时，规则至少包含一个正常数据转发的 `RuleAction`；没有正常转发动作时不要启动规则。
- `Properties.ResourceGroupId` 可选，未指定时进入默认资源组。`Fn::GetAtt` 可用输出为 `RuleId` 与 `ActionId`。

## 资源关系与操作决策

- 依赖链为“已有产品（`ProductKey`）→ 设备（`ALIYUN::IOT::Device`）→ 规则（`ALIYUN::IOT::Rule`）”。规则依赖目标设备及其所属产品，但不创建产品或设备。
- 引用同栈设备时，可通过 `Fn::GetAtt` 取 `ProductKey`、`DeviceName` 等输出建立隐式依赖；隐式依赖无法表达的顺序关系再用 `DependsOn` 声明。
- 不要靠资源书写顺序或硬编码运行期设备名表达依赖；需要实际设备名时显式引用设备输出。
- 复用已有规则时，先确认产品、实例、Topic、SQL 和动作均满足业务要求；本页不覆盖存量规则更新语义，修改前核对官方资源文档。
- 仅填写用户要求、必填或条件必填的属性，不主动补齐可选默认值，也不因本页示例额外添加资源或输出。

## 易错边界

- 规则的数据源 Topic 属性是 `ShortTopic`，不要凭 API/SDK 参数名写成 `Topic` 等近似属性。
- `TopicType` 是整型，`DataType` 是字符串枚举；两者类型和含义不能互换。
- `Rule.Name` 与 `Device.DeviceName` 的长度、字符与必填性不同，不要混用。
- 仅填 `Rule.Name` 可满足 schema，但不代表业务转发链路可用；还需按业务要求配置 Topic、SQL 与转发动作。
- 在 `Fn::Sub` 中保留 IoT 的 `${deviceName}` 字面量时，按 ROS 替换语法转义（例如 `${!deviceName}`）；也可改用 `Fn::Join` 或显式提供设备名。
- 未覆盖字段、嵌套结构与版本差异先查询官方资源 schema，不要凭字段名或 API/SDK 参数推断 ROS 层级。

## 使用与校验边界

- 模板应可解析为 JSON/YAML；`Ref` 目标须为已声明资源、参数或支持的伪参数，`Fn::GetAtt` 目标须为已声明资源且属性在其输出清单内。
- 本页仅支撑模板结构与引用判断，不证明云端库存、权限或部署结果；未实际执行校验或部署时不得宣称已通过。
- 用户明确指定的逻辑 ID、参数名、引用表达式和输出逐字保留。只有需求把标识符称为参数并给出参数名（如“参数名为 X”）才算单独指定；“另传/传入 A、B、C”是资源属性清单，不构成命名指定，清单内属性与补齐的必填属性都按调用方默认命名约定生成，通用规范示例的裸属性名写法只是演示。交付前自检：参数名等于属性原名且未被明确指定即漏套约定，改名并同步更新全部 `Ref`。判别与自检步骤见[设备注册排查专题](knowledge://clouds/aliyun/products/iot/device-registration-troubleshooting.md)。
- 必填参数靠不设 `Default` 表达；`Required` 仅前端展示、不参与校验，未被要求时不写入（见排查专题）。

## 相关导航

- [ROS 模板通用实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- [阿里云产品索引](knowledge://clouds/aliyun/products/index.md)

## 官方来源

- 物联网平台概述：<https://help.aliyun.com/zh/iot/product-overview/what-is-iot-platform>
- `ALIYUN::IOT::Device`：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454>
- `ALIYUN::IOT::Rule`：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-rule#concept-2009055>
- `ALIYUN::IOT::RuleAction`：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-ruleaction>
