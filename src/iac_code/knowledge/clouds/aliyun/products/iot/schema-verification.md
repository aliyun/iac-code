# IoT ROS schema 与引用核对

本文说明核对 IoT ROS 字段、引用与验证边界的方法。返回[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)。

## 查证顺序与来源选择

1. 先读本组专题中与资源对应的结论：[设备注册与凭据](knowledge://clouds/aliyun/products/iot/device-registration.md)、[规则与数据转发](knowledge://clouds/aliyun/products/iot/rule-and-forwarding.md)。
2. 需要未覆盖字段、完整枚举或版本差异时，核对官方资源 schema，例如 `ALIYUN::IOT::Device`、`ALIYUN::IOT::Rule`、`ALIYUN::IOT::RuleAction` 的资源定义，或 ROS `GetResourceType` 返回的目标类型 schema。
3. 需要动作配置结构时，核对对应动作类型的[CreateRuleAction](https://help.aliyun.com/zh/iot/developer-reference/api-5f8fe3)说明；需要 Topic 或 SQL 语义时，核对数据流转与 SQL 表达式文档。
4. 官方文档在不同语言或版本间表述不一致时，不要自行合并成“更宽松”的规则。以当前模板所依赖的资源 schema 为准；无法确认的字段保持未确认，并链接可核对的官方入口。

## `Ref` 与 `Fn::GetAtt` 合法路径

- `Ref` 只能引用已声明的资源、参数或 ROS 支持的伪参数。引用调用方提供的值时，用 `Ref` 指向已声明参数。
- `Fn::GetAtt` 只能作用于已声明资源；第二个元素必须在该资源官方输出清单内。Device 的输出清单见[设备注册与凭据](knowledge://clouds/aliyun/products/iot/device-registration.md)，Rule 与 RuleAction 的输出清单见[规则与数据转发](knowledge://clouds/aliyun/products/iot/rule-and-forwarding.md)。
- 两者目标集合不同：不能把参数或伪参数作为 `Fn::GetAtt` 的资源目标，也不能把需要资源输出属性的引用改写成 `Ref`。
- 嵌套字段必须核对官方 schema 的完整路径；不要从 API 参数名、SDK 对象名或 JSON 字符串内部字段推断 ROS 属性层级。`RuleAction.Configuration` 是 JSON 字符串，内部字段不属于 ROS 属性路径。

## 保留既有命名与表达式

- 用户明确指定的资源逻辑 ID、参数名、`Ref`／`Fn::GetAtt` 表达式和输出名称是输入约束，应逐字保留；不得为贴合示例而改名、加后缀或替换占位符。
- 修改既有模板时，只调整任务授权的 IoT 资源；未涉及资源、参数、条件和输出保持原样。
- 示例中的 `<设备逻辑ID>`、`<规则逻辑ID>` 等仅表示结构占位，不是可交付命名。

## 验证边界

- 模板应能解析为 JSON 或 YAML，且资源类型、属性名、枚举、长度、列表结构和引用路径符合目标官方 schema。
- 通过本地结构核对只证明模板语法与引用路径可解析，不证明产品库存、实例归属、权限、云端校验、部署结果或运行时健康。
- 未执行云端校验或部署时，不得宣称已通过；字段证据不全时，不要推断缺失的枚举、字符集或必填性。
- 敏感输出（例如 `DeviceSecret`）不应为了验证而暴露；需要排查时使用业务授权的凭据管理流程，不在知识库或模板中记录真实值。

## 官方入口

- [ALIYUN::IOT::Device](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)
- [ALIYUN::IOT::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-rule#concept-2009055)
- [ALIYUN::IOT::RuleAction](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-ruleaction)
- [ROS 模板通用实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
