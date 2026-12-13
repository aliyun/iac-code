# IoT ROS schema 与引用核对

本文说明核对 IoT ROS 字段、引用与验证边界的方法。返回[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)。

## 查证顺序与来源选择

1. 先读本组专题中与资源对应的结论：[设备注册与凭据](knowledge://clouds/aliyun/products/iot/device-registration.md)、[规则与数据转发](knowledge://clouds/aliyun/products/iot/rule-and-forwarding.md)。
2. 需要未覆盖字段、完整枚举或版本差异时，核对目标资源类型的 schema：有 `aliyun_api` 执行工具时调用 ROS `GetResourceType` 并传入 `ResourceType`（如 `ALIYUN::IOT::Device`）；没有该工具时，用 `aliyun_doc_search` 的 ROS 资源文档类目或本页末尾的官方资源定义链接核对 `ALIYUN::IOT::Device`、`ALIYUN::IOT::Rule`、`ALIYUN::IOT::RuleAction`。
3. `aliyun_api_doc` 取回的是某个 API 的接口元数据（例如 ROS `GetResourceType` 接口本身），不包含具体资源类型的属性表与输出清单，不能用它替代资源 schema 查询，也不要因它失败就判定资源类型不受支持。
4. 需要动作配置结构时，核对对应动作类型的[CreateRuleAction](https://help.aliyun.com/zh/iot/developer-reference/api-5f8fe3)说明；需要 Topic 或 SQL 语义时，核对数据流转与 SQL 表达式文档。
5. 官方文档在不同语言或版本间表述不一致时，不要自行合并成“更宽松”的规则。以当前模板所依赖的资源 schema 为准；无法确认的字段保持未确认，并链接可核对的官方入口。

## 查证暂时失败与重试

- 文档或元数据服务提示“暂时不可用”，或查询报出网络类错误（如域名解析失败 `Temporary failure in name resolution`、连接超时），都属临时故障，不是资源类型不受支持：按原参数重试同一查询一次，不要换成别的资源类型或放弃核对。
- 重试仍失败时，改用官方资源定义页（[Device](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)、[Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-rule#concept-2009055)、[RuleAction](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-ruleaction)）完成属性名、必填性与输出清单核对，并说明未完成云端 schema 校验；不要据不完整摘录推断缺失的枚举、字符集或必填性。
- 查证工具不可用不等于模板已验证，本地核对与云端校验的边界见下文「验证边界」。

## `Ref` 与 `Fn::GetAtt` 合法路径

- `Ref` 只能引用已声明的资源、参数或 ROS 支持的伪参数。引用调用方提供的值时，用 `Ref` 指向已声明参数。
- `Fn::GetAtt` 只能作用于已声明资源；第二个元素必须在该资源官方输出清单内。Device 的输出清单见[设备注册与凭据](knowledge://clouds/aliyun/products/iot/device-registration.md)，Rule 与 RuleAction 的输出清单见[规则与数据转发](knowledge://clouds/aliyun/products/iot/rule-and-forwarding.md)。
- 两者目标集合不同：不能把参数或伪参数作为 `Fn::GetAtt` 的资源目标，也不能把需要资源输出属性的引用改写成 `Ref`。
- 创建型资源的 `Fn::GetAtt` 输出清单与只读查询 API／数据源的返回字段不是同一集合，不能互相套用；按目标资源官方返回值清单核对。
- 嵌套字段必须核对官方 schema 的完整路径；不要从 API 参数名、SDK 对象名或 JSON 字符串内部字段推断 ROS 属性层级。`RuleAction.Configuration` 是 JSON 字符串，内部字段不属于 ROS 属性路径。

## 保留既有命名与表达式

- 用户明确指定的资源逻辑 ID、参数名、`Ref`／`Fn::GetAtt` 表达式和输出名称是输入约束，应逐字保留；不得为贴合示例而改名、加后缀或替换占位符。
- 区分「枚举属性」与「指定参数名」：调用方仅列出要传入的属性名（如 Device 的 `DeviceName`、`Nickname`）时，那是 ROS 属性清单，不是参数命名。除非调用方明确给出参数名，外部输入参数按调用方的命名约定统一生成（常见约定是资源逻辑 ID 拼接属性原名，如 `<逻辑ID>DeviceName`）；不要对枚举过的属性直接用属性名作参数名、对其余属性另用拼接名，造成同一模板两套命名。
- 逐个资源核对属性绑定：每个外部输入属性用 `Ref` 指向为该资源该属性声明的参数；多资源同名属性（如 `ProductKey`、`IotInstanceId`）按各自命名约定分别声明，除非调用方明确要求共享参数。不要把另一资源的输入参数误绑到当前属性。
- 参数定义只写调用方明确要求的字段：`Type` 按资源定义取值，`Default`、`AllowedValues`、`NoEcho`、`Description`、`AssociationProperty`／`AssociationPropertyMetadata` 等元数据仅在调用方明确指定时逐项写入；不要为“字段完整”或“可读”主动给参数补 `Description` 等未请求元数据，未被点名的参数定义保持原样。此约束新建与迁移同样适用，迁移的完整逐字保留清单见[设备配置迁移与既有配置保护](knowledge://clouds/aliyun/products/iot/device-config-migration.md)。
- 参数必填的表达方式是不设 `Default`：未设默认值且创建资源栈时未传值，ROS 会报错要求输入。参数定义中的 `Required` 仅是控制台前端展示标记，[官方 Parameters 说明](https://help.aliyun.com/zh/ros/user-guide/overview-10)明确它不参与参数校验；不要用它表达必填，也不要在调用方未明确要求时写入。
- 修改既有模板时只调整被授权的项；设备属性的可更新性、未被请求改动的逐字保留清单与字段级引用影响见[设备配置迁移与既有配置保护](knowledge://clouds/aliyun/products/iot/device-config-migration.md)。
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
- [ROS 参数（Parameters）定义](https://help.aliyun.com/zh/ros/user-guide/overview-10)
- [ROS 模板通用实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
