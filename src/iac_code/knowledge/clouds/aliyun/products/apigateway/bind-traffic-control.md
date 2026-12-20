# 绑定自定义流控策略

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::TrafficControlBinding` 用于设置 API 用户自定义流控（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-trafficcontrolbinding)）。在 ROS 栈中，它承担「把给定流控策略绑定到同一分组内指定环境的一批 API」这一配置动作：流控策略对象、网关实例、日志配置与只读数据源都不承担绑定职责，创建、更新或查询它们不能替代本资源的绑定声明。完整属性定义与可运行示例见官方资源文档。

## 何时声明

- **采用**：已确定流控策略、API 分组、目标环境和要绑定的 API 清单，需要随 ROS 栈把策略作用到这批 API 时，声明 `Type: ALIYUN::ApiGateway::TrafficControlBinding`。
- **不采用**：只创建或调整流控策略、只创建实例、只读取实例配置、只交付日志配置，或尚未确定 API 范围时，先完成对应决策；这些对象存在或创建成功都不是绑定完成的证据。
- **不是只读查询**：本类型不带 `DATASOURCE` 前缀，会随资源栈提交绑定配置；仅查看既有绑定关系不是本资源的用途。
- **最常见漏读**：把「流控策略已创建或已存在」当成「限流已完成」。策略存在只是前提之一；绑定声明缺失时，模板内没有资源承担绑定职责。
- **与插件绑定区分**：把插件作用到单个 API 的指定环境是另一资源 `ALIYUN::ApiGateway::PluginAttachment`，它三项必填且均不允许更新、有两个返回值，与本资源不同；前置条件与属性、输出差异见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)，不要互相套用输入或输出。
- **与签名绑定区分**：`ALIYUN::ApiGateway::SignatureBinding` 同样用 `ApiIds`、`GroupId`、`StageName` 描述范围，但第四项是 `SignatureId`（后端签名）而不是 `TrafficControlId`，绑定对象不同，不能互换输入（见[迁移后端签名绑定](knowledge://clouds/aliyun/products/apigateway/migrate-backend-signature-binding.md)）。

## 绑定输入逐项核对

以下事实按官方资源正文核实，可直接采用（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-trafficcontrolbinding)）：

- **绑定范围**：`ApiIds` 为 List、必填、允许更新，含义是要操作的 API 编号，一次最多 100 个。离线 `GetResourceType` 摘要另见列表长度最小 1；两处摘要都不是完整 API 编号校验规则，具体取值合法性以官方定义为准。
- **分组与环境**：`GroupId` 为 String、必填、允许更新，是要操作的 API 所属分组 ID；`StageName` 为 String、必填、允许更新，是单值环境而不是环境列表，取值仅 `TEST`、`PRE`、`RELEASE`；`PROD`、`ONLINE`、小写或自造组合都属枚举外，会导致模板不合法或绑定范围错误。跨环境纳管的拆分与合并语义见[迁移自定义流控绑定](knowledge://clouds/aliyun/products/apigateway/migrate-traffic-control-binding.md)。
- **策略**：`TrafficControlId` 为 String、必填、允许更新，是要操作的流控策略 ID。
- 四项缺任一项即不满足资源必填约束，模板不合法；不能用实例属性、数据源查询、日志配置字段或其他资源的枚举替代。四项均允许更新只表示属性值可随资源栈更新提交；改绑与解绑语义见[迁移自定义流控绑定](knowledge://clouds/aliyun/products/apigateway/migrate-traffic-control-binding.md)。
- 官方未说明 `ApiIds` 与 `GroupId` 的交叉校验规则，也不要假设云端会自动纠正不属于该分组的 API 编号；绑定前按业务清单核对 API 编号、分组与环境属于同一套部署对象。
- 一次绑定超过 100 个 API 会超出官方上限。官方正文未说明超限时的拆分、分批或多个绑定资源的合并语义，处置方式经官方渠道核实后再定，不要自行假定。

## 迁移既有策略与绑定

把栈外既有策略与绑定迁入 ROS 统一管理时，复用既有策略 ID、独立绑定声明、范围核对、差集与既有绑定状态分类，以及接管/导入、重复提交、更新改绑、删除解绑的决策清单与核实路径，见[迁移自定义流控绑定](knowledge://clouds/aliyun/products/apigateway/migrate-traffic-control-binding.md)；该页开头短路径给出迁移改写的最小阅读范围。

## 输出边界

官方资源正文标注 `Fn::GetAtt` 无返回值（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-trafficcontrolbinding)）：

- 本资源没有可读取的属性；`TrafficControlBindingId`、绑定状态、生效时间等输出属性名都不要臆造，也不要对本资源使用 `Fn::GetAtt`。
- 官方正文只说明 `Fn::GetAtt` 无返回值，未说明 `Ref` 引用本资源时的返回内容；调用方明确指定输出直接引用资源逻辑 ID 时按其写法原样保留，需要输出值时经官方渠道核实。
- 没有绑定状态输出，因此不能以「策略创建成功」「栈更新提交成功」证明限流已在云端生效；本页不对云端生效结果作断言。

## 官方未说明的依赖与适用边界

以下问题官方资源正文未说明，写入或排障前经[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-trafficcontrolbinding)、[产品指南](https://help.aliyun.com/zh/api-gateway/)或工单核实，不要据类型名、属性名或实例资源的形态结论推断：

- `TrafficControlId` 指向的流控策略是否必须预先存在，能否由同栈其他资源创建后再绑定，以及应通过什么依赖或顺序表达。
- `ApiIds` 对应的 API 是否必须预先存在、是否须先完成发布或处于指定状态。
- 接管/导入、重复提交、改绑与解绑语义见[迁移自定义流控绑定](knowledge://clouds/aliyun/products/apigateway/migrate-traffic-control-binding.md)，非迁移场景同样适用。
- 本类型适用的产品形态（传统 API 网关、云原生 API 网关或 AI 网关）及是否受传统 API 网关退市时间线影响；实例与数据源的形态归属依据是专享实例规格命名锚点，本类型没有对应锚点，不能套用。
- 云端限流生效结果、时序与状态查询入口。

## 排查顺序

出现输入参数、类型或输出问题时，先离线逐项核对，再考虑云端语义：

1. **资源是否承担职责**：确认模板存在独立的 `ALIYUN::ApiGateway::TrafficControlBinding` 资源，`Type` 写完整类型名，不用未解析占位或数据源类型替代；同时确认资源没有被条件错误跳过，绑定资源与输出按模板条件启停时沿用已声明条件名，不新造条件函数。条件启停只控制栈是否提交绑定声明，不等于云端解绑。不要只检查流控策略、实例或日志资源。
2. **输入是否绑对**：逐项回读 `ApiIds`、`GroupId`、`StageName`、`TrafficControlId` 的来源与下游引用，确认没有误用签名绑定的 `SignatureId`、插件绑定的 `ApiId`/`PluginId`，也没有把实例、数据源或日志配置字段当作绑定输入。调用方指定的输入来源优先于命名约定，被替换下来的原参数声明保留；命名与引用逐项核对见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。`ApiIds` 是列表型属性，入参 `Type` 用 `Json`。调用方要求对 `Json` 或敏感入参遮蔽回显时，在对应参数定义内设 `NoEcho: true`（创建/查看资源栈时参数值只输出星号，[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）；是否开启由调用方要求决定，不据产品枚举臆断。
3. **取值是否合法**：四项必填均已提供；`ApiIds` 数量按上节边界；`StageName` 在 `TEST`、`PRE`、`RELEASE` 内；业务上确认 API 属于指定分组、环境与策略指向同一套对象。
4. **复用与更新**：确认未为纳管重建既有策略；「允许更新」不等于原地改绑、替换或自动解绑，按[迁移自定义流控绑定](knowledge://clouds/aliyun/products/apigateway/migrate-traffic-control-binding.md)的保护清单核对。
5. **输出是否越界**：本资源没有 `Fn::GetAtt` 返回值；需要实例、数据源或日志配置输出时，分别按对应资源核对合法输出集，出现类型或输出错误时分别核对创建资源与只读查询各自支持的返回属性，不要从本资源代取，也不要把其他资源的输出归属套用到本资源。
6. **区分问题层级**：模板未声明、资源被条件跳过、字段值指向错误对象可在模板内核对；策略/API 前置条件、接管与重复提交、更新替换、云端生效与运行时状态按官方渠道核实，不凭部署成功推断。

字段未被专题覆盖、摘录被截断或版本冲突时，按[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)查官方资源定义。

本页是已核实摘要，不是完整 schema；未列出的字段不代表不存在，追加属性前先查官方 schema。
