# IoT 规则与数据转发

本文说明 `ALIYUN::IOT::Rule` 与 `ALIYUN::IOT::RuleAction` 的采用条件、依赖关系、Topic 与数据格式、SQL 片段、动作配置和占位符写法。返回[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)。

## 何时创建规则或动作

- 需要对指定产品或设备 Topic 的上报数据执行 SQL 处理、筛选或转发到其他云产品时，声明 `Rule`。
- 动作集合与规则同栈创建、同生命周期且不需要单独管理时，在 `Properties.RuleAction` 列表中内嵌声明；需要绑定已有规则、独立管理动作或跨栈复用时，声明独立 `ALIYUN::IOT::RuleAction`。
- 仅注册设备、下发指令或已有规则已满足业务时，不额外创建规则；已有规则复用前，核对产品、实例、Topic、数据格式、SQL 与动作目的地。

## 依赖与引用

- 规则作用于目标产品。`Properties.ProductKey` 可引用同栈 Device 的输出，例如 `{"Fn::GetAtt": ["<设备逻辑ID>", "ProductKey"]}`；该引用会建立隐式依赖。
- 需要拼接实际设备名时，显式引用 Device 的 `DeviceName` 输出，例如 `{"Fn::Join": ["/", [{"Fn::GetAtt": ["<设备逻辑ID>", "DeviceName"]}, "user/get"]]}`。不要硬编码运行期才生成的名称。
- 独立 RuleAction 通过 `Properties.RuleId` 绑定规则。绑定同栈规则时用 `{"Fn::GetAtt": ["<规则逻辑ID>", "RuleId"]}`；绑定存量规则时先取得其 RuleId。`RuleId` 是 Integer，创建动作后不可更新。
- 隐式依赖无法表达的业务顺序再用 `DependsOn`；不要仅靠资源书写顺序表达依赖。
- 设备侧字段变更会传导到规则与动作：设备名影响 Topic 拼接、`ProductKey` 影响作用范围、实例标识影响同栈一致性。逐项影响与既有配置保留见[设备配置迁移与既有配置保护](knowledge://clouds/aliyun/products/iot/device-config-migration.md)。

## Topic 与数据格式

- 数据源属性名是 `Properties.ShortTopic`，不要写成 `Topic` 或其他近似字段。基本格式为 `${deviceName}/topicShortName`，其中 `${deviceName}` 是 IoT Topic 占位符，不是 ROS 变量或伪参数。
- `Properties.TopicType` 是 Integer：`0` 表示基础通信或物模型通信 Topic，`1` 表示自定义 Topic，`2` 表示设备状态变化通知 Topic，完整格式为 `/as/mqtt/status/${productKey}/${deviceName}`。
- `+` 可替换 `${deviceName}`，表示产品下所有设备。自定义 Topic 还可按官方规则使用 `#`，表示匹配其后续层级；通配符适用范围见[官方 Topic 说明](https://help.aliyun.com/zh/iot/user-guide/configure-a-data-forwarding-rule)。
- `Properties.DataType` 是 String，默认 `JSON`，可选 `BINARY`，应与待处理设备数据格式一致。指定 `BINARY` 时，`TopicType` 不能为 `0`，且不支持转发到实例内时序数据存储、时序数据库、表格存储和云数据库 RDS 版。
- `TopicType` 与 `DataType` 的类型和含义不能互换：前者是整型 Topic 分类，后者是字符串数据格式枚举。

## SQL 与规则字段

- 官方 Rule schema 只把 `Properties.Name` 标为必填；其他属性在 schema 层面可选。可选不等于业务可用：要让规则实际处理并转发数据，仍需按业务配置 Topic、SQL、动作和启用状态。
- `Name` 长度为 1–30 个字节，可包含汉字、英文字母、日文、数字、下划线（`_`）和短划线（`-`）。
- `Select` 与 `Where` 只填写关键字后的内容：SQL 为 `Select a,b,c` 时填 `a,b,c`；SQL 为 `Where a>10` 时填 `a>10`。完整表达式写法见[SQL 表达式](https://help.aliyun.com/zh/iot/user-guide/sql-statements)。
- `RuleDesc` 不超过 100 个字符。`ResourceGroupId` 可选；未指定时规则进入默认资源组。
- `StartRule` 是 Boolean。设为 `true` 启用规则时，规则至少要包含一个正常数据转发动作；没有正常动作时不要启用。
- `Rule` 的 `Fn::GetAtt` 输出为 `RuleId` 与 `ActionId`。

## 内嵌动作与独立动作

- `Rule` 内嵌 `Properties.RuleAction` 是列表；设置时长度为 1–10。列表项使用 `Type`、`Configuration` 和可选 `ErrorActionFlag`。`Configuration` 是 JSON 字符串，结构随动作类型变化。
- 内嵌动作的 `ErrorActionFlag` 在官方 Rule schema 中是 String；独立 `ALIYUN::IOT::RuleAction` 中是 Boolean，默认 `false`，`true` 表示转发错误操作数据。两种写法不要混用，采用前按目标资源 schema 核对。
- 独立 RuleAction 必填 `Type`、`Configuration`、`RuleId`。当前官方页面列出的动作类型包括 `REPUBLISH`、`AMQP`、`DATAHUB`、`ONS`、`SMQ`、`FC`、`OTS`；不同区域或版本支持的目的地可能不同，完整定义见[官方 RuleAction 资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-ruleaction)。
- 独立 RuleAction 的 `IotInstanceId` 在 schema 中可选，但当前官方页面描述公共实例和企业版实例均需指定；该条件与 Device、Rule 不同，采用前核对目标 schema。
- `Configuration` 不是 ROS 对象，而是 JSON 字符串。例如 `REPUBLISH` 的常见配置包含 `topic` 与 `topicType`；完整字段和示例见[CreateRuleAction](https://help.aliyun.com/zh/iot/developer-reference/api-5f8fe3)。
- 独立 RuleAction 的 `Fn::GetAtt` 输出为 `ActionId`。

## 占位符与转发表达式

- 保留 IoT 的 `${deviceName}` 字面量时，优先用 `Fn::Join`。在 `Fn::Sub` 中需要写成 `${!deviceName}`，避免被 ROS 当作变量替换；规则见[Fn::Sub 官方说明](https://help.aliyun.com/zh/ros/user-guide/function-sub)。
- `${productKey}`、`${deviceName}`、`${tsl.event.identifier}` 等 IoT 占位符应按 IoT Topic 语义处理；只有用户要求或 ROS 表达式需要时才替换为实际值。
- 用户已指定的引用表达式、逻辑 ID和输出名称应逐字保留；本页示例仅说明结构，不能替代用户命名。
- 转发目的地及其业务字段由动作类型决定。写 `Configuration` 前先核对 CreateRuleAction 对应类型的完整字段，不要从字段名推断嵌套结构。

## 易错点

- 把 `ShortTopic` 写成 `Topic`，或把 IoT Topic 占位符误当作 ROS 变量。
- 把 `TopicType` 写成字符串，或把 `DataType` 当成 Topic 类型。
- 只填 `Name` 便认为转发链路可用；schema 可解析不等于 SQL、Topic 和动作满足业务。
- 在 `BINARY` 规则中选择 `TopicType=0` 或表格存储等不支持的目的地。
- 内嵌与独立 RuleAction 的 `ErrorActionFlag` 类型互相照抄。
- 对独立 RuleAction 直接套用 Device 或 Rule 的实例条件，未核对目标资源 schema。

## 官方依据

- [ALIYUN::IOT::Rule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-rule#concept-2009055)
- [ALIYUN::IOT::RuleAction 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-ruleaction)
- [CreateRuleAction API](https://help.aliyun.com/zh/iot/developer-reference/api-5f8fe3)
- [数据流转规则配置](https://help.aliyun.com/zh/iot/user-guide/configure-a-data-forwarding-rule)
- [SQL 表达式](https://help.aliyun.com/zh/iot/user-guide/sql-statements)
- [Fn::Sub](https://help.aliyun.com/zh/ros/user-guide/function-sub)
