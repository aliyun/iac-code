# 更新分组环境变量

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::StageConfig` 用于配置 API 分组中测试、预发、线上环境的环境变量（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-stageconfig)）。它按 `GroupId` 与单一 `StageName` 提交一组 `Variables`，首次交付与后续更新用同一类型，由栈负责新建或配置，不是只读查询；不创建 API 分组、API 或网关实例，不承担插件/流控/签名绑定或 API 发布职责。完整属性定义与可运行 YAML/JSON 示例见官方资源文档。

## 本页短路径

- **更新已随栈交付的变量**：读「更新边界」与「输入与取值」；合并/覆盖语义未证实，先按「核验路径」第 2 步核当前变量集合再定提交内容。
- **写输出或引用**：读「输出边界」；无 `Fn::GetAtt`，`Ref` 返回内容官方未说明，按调用方写法保留。
- **判断是否生效**：读「核验路径」第 3 步；栈成功、`UPDATE_COMPLETE` 与输出回显都不是生效证据。
- **首次交付或字段核对**：读「输入与取值」；调用方已指定逻辑 ID、参数命名、类型映射、`NoEcho`、`AllowedValues` 或引用写法时，按[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)的命名、属性集合、引用写法、参数字段最小化、`AllowedValues` 与 `Required` 条目定位，不必通读其他类型的校验清单。
- **报错定位**：模板校验与引用错误按「失败与重试」前两项修正；提交失败进入第三项；栈成功但变量未按预期变化回到核验路径，不原样重复提交。

## 何时采用与依赖

- **采用**：能逐项给出 `GroupId`、`StageName`、`Variables` 时声明本类型。一次声明只覆盖「一个分组＋一个环境」；测试、预发、线上都要设置变量时按环境分别声明，跨环境能否并存或合并官方正文未说明。
- **不采用**：只创建实例、分组或 API，只读查询实例配置，或交付日志、流控、签名、插件绑定时用对应资源；配置环境变量不等于发布 API，也不等于任何绑定动作。
- **分组依赖**：`GroupId` 须指向已存在的 API 分组（栈外既有分组或模板其他资源交付的分组），来源按调用方明确指定或上游资源的合法输出核对；本资源不创建分组，不臆造分组创建资源或 `DependsOn`。
- **与绑定资源区分**：`ALIYUN::ApiGateway::SignatureBinding`、`ALIYUN::ApiGateway::TrafficControlBinding` 也用 `GroupId`、`StageName` 描述范围，但绑定的是后端签名与自定义流控策略（见[迁移后端签名绑定](knowledge://clouds/aliyun/products/apigateway/migrate-backend-signature-binding.md)、[绑定自定义流控策略](knowledge://clouds/aliyun/products/apigateway/bind-traffic-control.md)）；`ALIYUN::ApiGateway::PluginAttachment` 把插件作用到 API（见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)）。它们都不设置环境变量，本资源也不承担绑定，属性集与输出集不能互换。
- **适用形态官方正文未说明**：产品指南区分云原生 API 网关与 AI 网关（[产品指南](https://help.aliyun.com/zh/api-gateway/)），但资源正文未说明该配置适用于哪种网关形态；不据类型名、属性名或 `ALIYUN::ApiGateway::Instance` 的传统专享实例归属推断适用性，跨形态使用前按官方资源目录与产品文档核实。形态选型见[选择网关产品形态与专享实例](knowledge://clouds/aliyun/products/apigateway/instance-form-selection.md)。

## 输入与取值

以下事实按官方资源正文与 schema 摘要核实（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-stageconfig)）：

- `GroupId`：String、必填、允许更新，要设置变量的 API 分组 ID，官方约束列为「无」。
- `StageName`：String、必填、允许更新，需要设置变量的环境名称，单值，取值仅 `TEST`（测试）、`PRE`（预发）、`RELEASE`（线上）；`PROD`、`ONLINE`、小写或自造组合都在枚举外，也不要把多个环境写入同一 `StageName`。
- `Variables`：Map、必填、允许更新，环境变量的定义，采用自定义 key-value 键值对格式，最多支持设置 50 个环境变量（schema 标注 `Length.Max=50`）。超限时先精简变量定义；若用模板参数承载，按 ROS 参数语法用 `Json` 对象接入（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)），不要改成 String 或列表；调用方为该属性指定单一专用入参时，整份 Map 由该参数承载，不另建同义参数，也不按键拆成多个参数；键名/键值长度等完整规则以官方定义为准，摘录未给出则不推断。
- **必填不可删减**：缺任一项模板即不合法；输出只取部分字段、调用方要求最小字段或「不添加额外字段」都不能删必填。JSON 可解析、参数与引用自洽不代表必填校验通过。
- **不要误用其他资源的输入**：本页已核实的必填输入为上述三项；写入 `ApiIds`、`SignatureId`、`TrafficControlId`、`PluginId`、`InstanceId` 等会引入其他资源的属性与多余参数。出现输入参数问题时先逐项核对是否误用了另一资源的输入，再核对命名规则与下游引用。
- **参数取值限制按请求写**：`StageName` 枚举只用于核对传入值合法，不是给参数添加 `AllowedValues` 的依据；取值清单、排序与参数字段最小化按[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)逐字段找出处。

## 更新边界：允许更新不等于合并/覆盖或生效

三项属性均「允许更新」只表示 schema 允许在栈更新中修改属性值：更新已随栈交付的变量时，沿用原资源逻辑 ID 与已声明条件，原地修改该资源的 `Properties`（尤其是 `Variables`）提交新值；新建同分组同环境的第二个本资源或移除重建都不是已证实的「追加」/「刷新」手段。调用方要求按条件启停交付时，资源与对应输出按同一已声明条件核对；条件为假本次不提交配置，其对既有变量的处置官方未说明。以下边界官方正文未说明，不臆断：

- **变量合并/覆盖语义**：更新 `Variables` 是整体替换还是增量合并、本次未列出的既有变量（含栈外设置的变量）如何处置、删除某个键如何表达，官方正文未说明。不把「允许更新」当成合并或覆盖承诺，也不默认未列出的变量必然保留或必然删除；同一分组同一环境声明多个本资源时如何合并、覆盖或冲突同样未说明，不要指望叠加声明追加变量或拆分声明绕过 50 项上限。
- **改指目标**：更换 `GroupId` 或 `StageName` 是原地改指还是触发替换、原分组与原环境的变量如何处置，官方未说明；变更前核实，不承诺原地生效或自动清理。
- **发布前置**：变量生效是否要求 API 已发布或重新发布，官方正文未说明。「绑定或解绑前 API 须处于发布状态」是[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)的约束，不要套用到本资源，也不反过来承诺本资源无需发布。
- **运行时生效**：栈创建或更新成功、资源状态 `CREATE_COMPLETE`/`UPDATE_COMPLETE`、输出回显逻辑 ID，都只证明 ROS 受理并提交了配置或引用成立，不证明变量已在网关运行时生效或已被 API 消费；不得用栈成功或输出回显证明变量已生效。

## 输出边界

- 官方资源正文标注 `Fn::GetAtt` 无返回值，资源目录的可用输出属性为空（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-stageconfig)）。不臆造 `StageConfigId`、`Variables` 回显、`GroupId`、`StageName`、`Status`、生效时间等输出，也不从实例、数据源或绑定资源代取分组与环境信息；三项属性是输入，不是返回值。需要分组 ID 或环境值时引用模板输入或调用方明确指定的来源。实例与数据源的输出归属见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- 官方摘录未说明 `Ref` 引用本资源时的返回内容。调用方明确指定输出直接引用资源自身逻辑 ID、不读取属性时按其写法原样保留（如 `{"Ref": "<资源逻辑ID>"}`），不要换成 `Fn::GetAtt` 去读不存在的属性；该输出不是变量内容或生效证据。需要其他输出值时经官方渠道核实（引用核验见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)）。
- 创建资源与只读查询支持的返回属性不同；出现类型或输出错误时分别核对，不跨类型代取。

## 失败与重试

- **模板校验报错**：按「输入与取值」修正原资源属性（缺必填、枚举越界、`Variables` 非 Map 或超 50 项、误用他资源输入）；不靠删必填、改类型、拆分声明或新增输出绕过。只更新变量时 `GroupId`、`StageName` 原样保留。
- **引用或输出报错**：本资源无返回属性，`Fn::GetAtt` 取任何属性名都属臆造；改回调用方指定写法（如直接 `Ref` 逻辑 ID）或模板输入，按「输出边界」核对，不跨类型代取。
- **更新提交失败**：先核实 `GroupId` 的 API 分组与 `StageName` 的环境是本次目标且已存在，再核对变量数量与官方完整键值规则；摘录未给出的限制经官方资源文档或控制台核实后再改，不臆造错误码或修复动作。
- **重试边界**：原样重复提交同一份 `Properties` 不改变合并/覆盖语义，也不是生效证据；语义未核实前不反复提交可能处置栈外变量的更新。工具失败、未覆盖或约束截断按[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)的核实顺序处置，不放宽必填、枚举与 50 项上限。

## 核验路径

1. **模板侧**：按「输入与取值」「输出边界」逐项核对三项必填、`StageName` 枚举、`Variables` 为 Map 且不超过 50 项、无 `Fn::GetAtt` 输出，以及调用方指定的参数命名、取值限制、条件与引用写法（见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)）。
2. **更新前**：经官方资源文档、分组环境变量操作文档或控制台核实合并/覆盖与改指语义；接管栈外已设置的变量时先核对当前变量集合，再决定 `Variables` 的完整内容，并评估栈外变量处置与回退路径。未核实前不提交可能破坏既有变量的变更。
3. **生效判断**：经官方产品文档或控制台给出的查询入口核实目标 `GroupId`/`StageName` 的变量实际取值，并在该环境验证 API 实际调用行为，如实记录核验路径与结果；官方摘录未给出具体查询动作，不臆造动作名或状态输出（[产品指南](https://help.aliyun.com/zh/api-gateway/)）。栈成功、`Ref` 回显或 JSON 可解析都不是生效证据，本页不虚构验证步骤或生效时间。

其他未证实边界（删除配置对已设变量的影响、跨环境或跨栈复用）同样不推断其存在或缺失，使用前经官方渠道核实。本页是已核实摘要，不是完整 schema；未列出的字段不代表不存在，追加属性前先查官方资源定义。
