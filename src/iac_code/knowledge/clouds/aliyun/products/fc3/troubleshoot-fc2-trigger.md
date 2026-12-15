# 排查 FC 2.0 触发器配置

返回入口：[函数计算 FC ROS 产品参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

何时采用：在既有 FC 2.0 服务下为函数接入 OSS、定时、HTTP 等事件入口，或提交、更新 `ALIYUN::FC::Trigger` 模板前后排查配置错误时。触发器集中管理事件源到函数的调用规则：事件发生且满足触发器定义的规则时，事件源调用对应函数。它是创建与配置触发器的管理资源，不是只读查询；只需读取服务或别名信息时用 `DATASOURCE::FC::*`，数据源不能承接创建。官方定义见 [ALIYUN::FC::Trigger](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-trigger)。本页的必填、条件必填、命名与更新约束已按官方属性表核对，可直接用于模板判定，不必为同一结论重复查证；官方链接用于本页未覆盖的字段与完整枚举。以下属性名均指资源 `Properties` 下的字段。

## 先选对资源族并核对绑定

- 版本线索先于目录名与新旧：`ALIYUN::FC::` 与 `ALIYUN::FC3::` 是两套独立 Schema 与官方目录（`aliyun-fc-trigger`、`aliyun-fc3-trigger`）。需求只写产品名“FC”而未写 3.0/FC3 时，按 `ALIYUN::FC::Trigger` 的服务—函数形态核对必填与绑定；明确写出 FC 3.0/FC3、顶层函数或无服务层时才用 `ALIYUN::FC3::Trigger`。
- 出现服务、`ServiceName` 或服务级共享配置等线索 → 必为 FC 2.0；线索冲突时以需求明确写出的版本与组织形态为准。不要因知识库入口在 fc3 目录、FC3 较新、FC3 必填项更少或先读到 FC3 专题而改选 FC3；官方文档或 ROS 资源类型元数据查询（如 `GetResourceType`）暂时不可用时，按本页已核对的约束继续判断，不据此认定资源不支持或改选资源族。
- 选错族会同时引出两类错误：外部输入缺服务绑定（输入参数不完整）与资源类型、属性不匹配。FC 2.0 触发器比 FC3 多一个 `ServiceName` 必填绑定，外部输入项随所选族的必填清单变化，逐项建立后再核对命名与下游引用。
- 目标函数挂在 FC 2.0 服务下（既有服务或同栈 `ALIYUN::FC::Service`）→ 用 `ALIYUN::FC::Trigger`，必填项含 `ServiceName`。目标是 FC 3.0 顶层函数（无服务层）→ 用 `ALIYUN::FC3::Trigger`，它没有 `ServiceName` 属性，见[为 FC3 函数接入事件触发器](knowledge://clouds/aliyun/products/fc3/attach-fc3-trigger.md)。
- 两族触发器都使用 `TriggerType` 属性名：需求中出现 `TriggerType` 不能推出资源族，按目标函数是否从属服务判断；需求未给服务层线索时按上面的产品名/版本线索判断，不默认 FC3。把 FC3 的输入清单套到 FC 2.0 会漏掉 `ServiceName` 必填绑定；反向套用会多写不存在的属性。
- 服务与函数须已存在或同栈创建，层级与命名见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)。复用既有服务与函数时只声明触发器，不在栈内重建二者；`ServiceName`、`FunctionName` 复用走 `Ref` 参数，同栈走 `Fn::GetAtt` 取服务/函数资源的 `ServiceName`、`FunctionName` 输出。
- 出现输入参数问题时逐资源核对：每个属性是否绑定承载该语义的输入，参数命名与下游引用是否一致，是否误把交付开关、模式参数或另一资源的输入接到 `ServiceName`、`FunctionName` 等业务属性上。参数类型未定时按它绑定的属性的官方类型补齐，不按参数名猜测：`ServiceName`、`FunctionName`、`TriggerName`、`TriggerType` 为字符串用 `String`，`TriggerConfig` 为 Map 用 `Json`。

## 五项必填与命名

- 必填：`ServiceName`、`FunctionName`、`TriggerName`、`TriggerType`、`TriggerConfig`，缺一即配置不完整。
- `ServiceName`：长度 1~128 个字符。`TriggerName`：长度 1~128 个字符，以英文字母或下划线（_）开头，可包含数字、英文字母、短划线（-）和下划线（_）；不能以数字或短划线开头。
- `FunctionName` 填目标函数名，须与既有函数一致。`TriggerType` 官方属性表列出的类型包括 `oss`、`log`、`tablestore`、`timer`、`mns_topic`、`cdn_events`、`http`，完整取值与约束以官方 Schema 为准。`TriggerConfig` 的结构随类型不同，必须与 `TriggerType` 配套。
- `Qualifier` 可选，指定服务版本或别名（官方示例 `LATEST`）；其余字段与更新语义以官方 Schema 为准。

## 按类型判断 InvocationRole 与 SourceArn

官方属性表把这两项标为“必须：否”，但是否必须填写由触发器类型决定，提交模板前先按类型判断：

| 触发器类型 | InvocationRole | SourceArn |
|---|---|---|
| `timer`（定时）、`http` | 无需指定 | 无需指定 |
| 官方所列其他类型（`oss`、`log`、`tablestore`、`mns_topic`、`cdn_events`） | 必须指定 | 必须指定 |

- 不能把 Schema 的“可选”读成无条件可省略；在 OSS 等类型上漏配调用角色或事件源 ARN 会使配置不完整。未列出的类型先查官方定义，不据本表推断。`TriggerType` 由外部输入传入时，按该输入允许的每种类型分别判断这两项，不能只按其中一种类型省略。
- `InvocationRole`：授予事件源代表用户调用函数的角色 ARN，常见示例形如 `acs:ram::<账号ID>:role/<角色名>`。它与 FC 2.0 服务级 `Role` 用途不同，不可互相替代。可信实体与策略按类型区分，不能把 OSS 的组合套到其他类型：官方分类型表格中 `oss`、`cdn_events`、`mns_topic`、`log` 的可信实体分别是云服务 `oss.aliyuncs.com`、`cdn.aliyuncs.com`、`mns.aliyuncs.com`、`log.aliyuncs.com`，而 Tablestore（表格记为 `ots`）的可信实体是官方指定的阿里云账号，不是云服务。策略动作也随类型不同：`oss`、`cdn_events` 为 `fc:InvokeFunction`，`log` 为 `log:PostLogStoreLogs`，`ots` 为 `fc:InvokeFunction` 加 `ots` 读类动作，`mns_topic`（表格记为 `mns`）为 `dm:BatchSendMail`、`dm:SingleSendMail`、`dm:Query`，不要照其他类型套用 `fc:InvokeFunction`。账号 ID 与完整动作清单以[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-trigger)为准，不凭示例互推。
- `SourceArn`：事件源 ARN，格式随类型不同。OSS 常见示例 `acs:oss:cn-shanghai:12345:mybucket` 只作示例，不是完整格式定义；各类型完整 ARN 格式查官方文档。
- 两项同为 ARN 但语义不同、不可互换：角色 ARN（形如 `acs:ram::<账号ID>:role/<角色名>`）填 `InvocationRole`，事件源 ARN（如 OSS 的 `acs:oss:…`）填 `SourceArn`。排查时回读各自的输入来源，确认没有接反，也没有把其他资源的角色或 ARN 输入接到这两项上。
- 角色信任策略与授权是否生效、事件源是否存在、ARN 是否指向目标资源，模板离线校验不能证明，须部署方在目标账号核实。

## HTTP 的创建时机与互斥

- HTTP 触发器只能在创建函数时创建：不能给既有函数事后追加 HTTP 触发器；需要 HTTP 入口时把它放到函数创建阶段一并规划。
- HTTP 触发器不能与其他类型的触发器同时存在：同一函数已有其他触发器时不能再加 HTTP，反之亦然。“既有函数 + 追加 HTTP + 保留其他触发器”的组合不成立，需重新规划函数创建或改用其他事件入口类型。
- 模板可判定：目标函数是否同栈新建、栈内是否同时声明了 HTTP 与其他类型触发器。需部署方验证：既有函数当前已有哪些触发器、追加是否违反互斥；既有触发器清单不在模板可见范围内。

## TriggerConfig 配套与不可更新属性

- `TriggerConfig` 是 Map，必填、允许更新，内部结构随 `TriggerType` 不同。定时类型的资源定义摘要记为包含大驼峰 `CronExpression` 与 `Enabled` 的对象，无需事件源 ARN；内层完整字段与大小写以本族官方 Schema 为准。FC3 触发器的小驼峰 `cronExpression`/`enable`/`payload` 属另一族，不可照搬到这里，也不反向套用。
- 配置由调用方以 Json 参数承载时，资源侧只把该输入绑定到 `TriggerConfig`，内层键名与取值属于输入内容，不是 ROS 顶层属性；不要因内层写法存疑而改写顶层属性名或改选资源族。
- 不允许更新：`ServiceName`、`FunctionName`、`TriggerName`、`TriggerType`、`SourceArn`。改服务、改函数、改名、改类型、改事件源都不能按原地更新处理；应规划新触发器并处置旧触发器，同步核对下游引用，具体替换行为以官方定义和部署结果为准。
- 允许更新：`TriggerConfig`、`InvocationRole`。调整调度配置、启用状态或调用角色可走更新；临时停用定时入口属于 `TriggerConfig` 的启用开关调整，不必替换资源。
- 变更前先判断请求落在哪一类：只改配置或角色 → 更新；触及名称、类型、服务、函数、事件源 → 替换规划。替换触发器时继续复用既有服务与函数，不重建它们。

## 可引用输出与验证归属

- `Fn::GetAtt` 可取 `TriggerId`、`TriggerName`、`FunctionName`、`ServiceName`、`UrlInternet`（公网连接地址）、`UrlIntranet`（私网连接地址）；其余输出以官方 Schema 为准。读取触发器名称用 `TriggerName` 输出，不要用 `Ref` 引用资源本身替代返回属性；`Ref` 的返回值以官方 Schema 为准。
- 两族的名称输出都是 `TriggerName`；FC 2.0 另有 `ServiceName` 输出，FC3 无服务层因而不提供该输出，不要跨族借用属性名。
- 创建资源与只读查询的返回属性分别核对：本类型是管理资源；查询既有服务或别名用 `DATASOURCE::FC::Services`、`DATASOURCE::FC::Aliases`，输出清单不同，不跨资源借用属性名。
- 模板可判定：五项必填与命名、按类型的条件必填、`TriggerType` 与 `TriggerConfig` 是否配套、栈内 HTTP 创建时机与互斥、引用绑定与参数类型、变更是否触及不可更新属性、输出属性是否存在。
- 部署方验证：服务、函数与事件源是否存在，角色信任策略与授权，既有触发器清单，实际触发与调用结果，定时是否实际执行，HTTP/URL 可达性，用户代码行为。模板生成与离线校验不等于部署验证。

## 常见故障排查顺序

1. 类型或配置报错：先按版本与服务层线索确认资源族，再核对 `TriggerType`/`TriggerConfig` 是否配套、五项必填与命名约束。
2. OSS 等类型缺角色或事件源：按类型补齐 `InvocationRole`、`SourceArn`，不因 Schema 标可选而省略；两项已填仍不触发时，先确认角色 ARN 与事件源 ARN 没有接反，再按类型核对可信实体与策略动作。
3. HTTP 创建失败或冲突：核对“随函数创建”与“与其他类型互斥”，既有函数事后追加 HTTP 需调整设计。
4. 栈更新被拒：对照不可更新清单做替换规划，不重建服务与函数。
5. 名称或绑定异常：回读 `ServiceName`、`FunctionName` 的引用来源与命名约束，确认未误接无关输入。
6. 输出属性不存在：分清创建资源与只读数据源，再核对各自官方返回值。
