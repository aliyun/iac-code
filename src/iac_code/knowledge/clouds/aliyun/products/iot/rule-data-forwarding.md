# 规则数据处理与转发（ALIYUN::IOT::Rule）

何时采用：对设备 Topic 上报数据做 SQL 处理、转发到其他云产品或实例内存储时声明 `ALIYUN::IOT::Rule`。选型结论、依赖链与复用已有规则的核对项见主入口[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)，本页只给字段级配置与易错边界，不重复这些结论。

## 字段约束与配置判断

- `Name` 必填，1–30 个字节，可含汉字、英文字母、日文、数字、下划线（`_`）与短划线（`-`）；完整约束见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-rule#concept-2009055)。
- `TopicType` 为整型：`0` 基础通信或物模型通信 Topic，`1` 自定义 Topic，`2` 设备状态变化通知 Topic（格式 `/as/mqtt/status/${productKey}/${deviceName}`）。数据源 Topic 属性是 `ShortTopic`，格式 `${deviceName}/topicShortName`，不要凭 API/SDK 参数名写成 `Topic` 等近似属性；`${deviceName}` 是 IoT Topic 占位符，不是 ROS 变量或伪参数，`+` 可替换它表示产品下所有设备，自定义 Topic 还可按官方规则用 `#`。
- `DataType` 默认 `JSON`，可选 `BINARY`，应与待处理设备数据格式一致；`BINARY` 时 `TopicType` 不能为 `0`，且不支持转发到实例内时序数据存储、时序数据库、表格存储或云数据库 RDS 版。`TopicType` 整型与 `DataType` 字符串枚举的类型和含义不能互换。
- `Select` / `Where` 只填关键字后的内容：`Select a,b,c` 填 `a,b,c`，`Where a>10` 填 `a>10`；完整表达式见官方 SQL 表达式说明。
- `RuleAction` 设置时长度 1–10，列表项含 `Type` 与 `Configuration`（JSON 字符串），可含 `ErrorActionFlag` 标记错误数据转发；动作类型与配置结构以[官方 RuleAction 说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-ruleaction)为准。`StartRule` 为 `true` 时至少须有一个正常数据转发的 `RuleAction`，没有正常转发动作时不要启动规则。
- `ResourceGroupId` 可选，未指定进入默认资源组。`Fn::GetAtt` 输出为 `RuleId` 与 `ActionId`。

## 易错边界

- 仅填 `Rule.Name` 可满足 schema，但业务转发链路还需按需配置 Topic、SQL 与转发动作。
- `Fn::Sub` 中保留 IoT 的 `${deviceName}` 字面量须按 ROS 语法转义（如 `${!deviceName}`），也可改用 `Fn::Join` 或显式提供设备名。

## 相关页面

- 主入口：[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)
- 官方 Rule 资源文档：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-rule>
- 官方 RuleAction 说明：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-ruleaction>
