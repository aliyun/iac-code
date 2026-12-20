# 绑定自定义流控策略

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::TrafficControlBinding` 用于设置 API 用户自定义流控（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-trafficcontrolbinding)）。在 ROS 栈中，它承担「把给定流控策略绑定到同一分组内指定环境的一批 API」这一配置动作：不是流控策略对象，不是网关实例，不是日志配置，也不是只读数据源。创建或更新策略、创建实例、查询实例或配置日志，都不能替代本资源的绑定声明。本页只覆盖必填条件、输出边界与配置排查；完整属性定义与可运行示例见官方资源文档。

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
- **分组与环境**：`GroupId` 为 String、必填、允许更新，是要操作的 API 所属分组 ID；`StageName` 为 String、必填、允许更新，取值仅 `TEST`、`PRE`、`RELEASE`。`PROD`、`ONLINE`、小写或自造组合都属枚举外，会导致模板不合法或绑定范围错误。
- **策略**：`TrafficControlId` 为 String、必填、允许更新，是要操作的流控策略 ID。
- 四项缺任一项即不满足资源必填约束，模板不合法；不能用实例属性、数据源查询、日志配置字段或其他资源的枚举替代。四项均允许更新只表示属性值可随资源栈更新提交，官方未说明更新是原地更新还是触发替换，也未说明解绑语义。
- 官方未说明 `ApiIds` 与 `GroupId` 的交叉校验规则，也不要假设云端会自动纠正不属于该分组的 API 编号；绑定前按业务清单核对 API 编号、分组与环境属于同一套部署对象。
- 一次绑定超过 100 个 API 会超出官方上限。官方正文未说明超限时的拆分、分批或多个绑定资源的合并语义，处置方式经官方渠道核实后再定，不要自行假定。

## 输出边界

官方资源正文标注 `Fn::GetAtt` 无返回值（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-trafficcontrolbinding)）：

- 本资源没有可读取的属性；`TrafficControlBindingId`、绑定状态、生效时间等输出属性名都不要臆造，也不要对本资源使用 `Fn::GetAtt`。
- 官方正文只说明 `Fn::GetAtt` 无返回值，未说明 `Ref` 引用本资源时的返回内容；调用方明确指定输出直接引用资源逻辑 ID 时按其写法原样保留，需要输出值时经官方渠道核实。
- 没有绑定状态输出，因此不能以「策略创建成功」「栈更新提交成功」证明限流已在云端生效；本页不对云端生效结果作断言。

## 官方未说明的依赖与适用边界

以下问题官方资源正文未说明，写入或排障前经[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-trafficcontrolbinding)、[产品指南](https://help.aliyun.com/zh/api-gateway/)或工单核实，不要据类型名、属性名或实例资源的形态结论推断：

- `TrafficControlId` 指向的流控策略是否必须预先存在，能否由同栈其他资源创建后再绑定，以及应通过什么依赖或顺序表达。
- `ApiIds` 对应的 API 是否必须预先存在、是否须先完成发布或处于指定状态。
- 更新任一必填属性是原地更新绑定还是触发替换，替换对既有限流关系的影响，以及解绑的完整语义。
- 本类型适用的产品形态（传统 API 网关、云原生 API 网关或 AI 网关）及是否受传统 API 网关退市时间线影响；实例与数据源的形态归属依据是专享实例规格命名锚点，本类型没有对应锚点，不能套用。
- 云端限流生效结果、时序与状态查询入口。

## 排查顺序

出现输入参数、类型或输出问题时，先离线逐项核对，再考虑云端语义：

1. **资源是否承担职责**：确认模板存在独立的 `ALIYUN::ApiGateway::TrafficControlBinding` 资源，`Type` 写完整类型名，不用未解析占位或数据源类型替代；同时确认资源没有被条件错误跳过，绑定资源与输出按模板条件启停时沿用已声明条件名，不新造条件函数。不要只检查流控策略、实例或日志资源。
2. **输入是否绑对**：逐项回读 `ApiIds`、`GroupId`、`StageName`、`TrafficControlId` 的来源，先确认没有误用交付开关、另一属性或另一资源所需的输入，再核对参数名与调用方命名约束。调用方要求「按逻辑 ID 拼接属性原名」时，参数名是绑定资源逻辑 ID 与属性原名相连；类型名段 `TrafficControlBinding` 不是逻辑 ID，也不是参数名前缀。`ApiIds` 是列表型属性，对应入参 `Type` 用 `Json`。
3. **取值是否合法**：四项均非空；API 数量不超过 100；`StageName` 在 `TEST`、`PRE`、`RELEASE` 内；业务上确认 API 属于指定分组、环境与策略指向同一套对象。
4. **输出是否越界**：本资源没有 `Fn::GetAtt` 返回值；需要实例、数据源或日志配置输出时，分别按对应资源核对合法输出集，不要从本资源代取，也不要把其他资源的输出归属套用到本资源。
5. **区分问题层级**：模板未声明、资源被条件跳过、字段值指向错误对象可在模板内核对；策略/API 前置条件、更新替换、云端生效与运行时状态按上节官方渠道核实，不凭部署成功推断。

输入参数错误时，逐个资源核对调用方的明确绑定、其余参数命名规则和下游引用，检查是否误用另一资源的输入；类型或输出错误时，分别核对创建资源与只读查询各自支持的返回属性。通用字段核对、引用保留与工具失败处置见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。

本页是已核实摘要，不是完整 schema；未列出的字段不代表不存在，追加属性前先查官方 schema。
