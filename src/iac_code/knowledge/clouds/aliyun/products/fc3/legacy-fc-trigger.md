# 旧版 FC 2.0：事件触发器

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

`ALIYUN::FC::Trigger` 只用于旧版 FC 2.0 模板：函数从属于 `ALIYUN::FC::Service`，当 OSS 上传、日志投递、Tablestore 数据变更、MNS 主题消息、CDN 事件、定时任务或 HTTP 请求需要自动调用函数时，用 `ServiceName` 与 `FunctionName` 共同定位目标函数并声明事件入口（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-trigger)）。触发器提供集中管理事件源的方式：事件满足触发规则时，由事件源调用对应函数。FC3 无服务层，触发器用 `ALIYUN::FC3::Trigger`，见[配置事件触发器](knowledge://clouds/aliyun/products/fc3/trigger.md)；两套类型的字段结构与返回值不可混用。

服务与函数可同栈创建，也可复用已有对象：同栈创建时先声明 Service 与 Function，触发器的 `ServiceName`、`FunctionName` 分别取对应资源输出；复用已有对象时由调用方参数传入并 `Ref`。只查询既有触发器列表用 `DATASOURCE::FC::Triggers`，不要为查询声明管理资源，见[触发器列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-triggers.md)。服务与函数本身的写法见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)。

## 按事件源选型

官方旧版类型页列出的 `TriggerType` 取值为 `oss`、`log`、`tablestore`、`timer`、`mns_topic`、`cdn_events`、`http`。先按事件源选择类型，再按类型补齐条件字段，不要先写通用模板再猜测配置：

- OSS 对象事件用 `oss`；日志服务触发用 `log`；Tablestore 数据变更用 `tablestore`；MNS 主题消息用 `mns_topic`；CDN 事件用 `cdn_events`；周期任务用 `timer`；HTTP 请求入口用 `http`。
- `timer` 与 `http` 无需指定 `InvocationRole` 和 `SourceArn`，模板中应省略，不要为了“统一”补空字符串或默认值。
- 其余五类触发器必须同时指定 `InvocationRole` 与 `SourceArn`：前者授权事件源代表用户调用函数，后者指向具体事件源；不能靠函数自身执行角色替代。
- `http` 只能在创建函数时创建，且不能与其他类型的触发器同时存在。需要 HTTP 入口时应随函数创建完成；目标函数已有其他触发器时不要混排 `http`。
- `TriggerConfig`（Map）必填，结构随 `TriggerType` 变化。官方示例中 timer 常见包含 `CronExpression` 与 `Enabled`；其他类型的事件、过滤、日志库、实例或主题字段不同，完整结构与可运行示例查[官方类型页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-trigger)，不要跨体系照抄 FC3 配置。

## 角色与事件源 ARN

`InvocationRole` 授予事件源代表用户调用函数的权限，不是函数执行角色；`SourceArn` 指向具体事件源，不要用事件源名称或其他资源 ARN 替代。两者的格式与授权要求随事件源不同，官方类型页列出的对应包括：

- `oss`：可信实体为阿里云服务 `oss.aliyuncs.com`，策略包含 `fc:InvokeFunction`。
- `log`：可信实体为阿里云服务 `log.aliyuncs.com`，策略包含 `log:PostLogStoreLogs`。
- `tablestore`（官方角色表记作 `ots`）：可信实体为阿里云账号 `1604337383174****`，策略包含 `fc:InvokeFunction` 与 `ots:BatchGet*`、`ots:Describe*`、`ots:Get*`、`ots:List*`。
- `mns_topic`（官方角色表记作 `mns`）：可信实体为阿里云服务 `mns.aliyuncs.com`，策略包含 `dm:BatchSendMail`、`dm:SingleSendMail`、`dm:Query`。
- `cdn_events`（官方角色表记作 `cdn`）：可信实体为阿里云服务 `cdn.aliyuncs.com`，策略包含 `fc:InvokeFunction`。

`SourceArn` 的完整格式与示例随事件源不同，需按官方类型页逐项核对。角色与事件源是否已存在、授权是否有效、通知或调用是否可达属账号侧事实，模板与离线校验只能核对结构和引用。

## 输入、更新与输出

`ServiceName`、`FunctionName`、`TriggerName`、`TriggerType`、`TriggerConfig` 必填；`Qualifier` 可选，用于指定服务版本或别名；需新建别名或调整灰度分流时用 `ALIYUN::FC::Alias`，约束与输出见[别名创建与灰度发布](knowledge://clouds/aliyun/products/fc3/legacy-fc-alias.md)。`ServiceName` 长度 1~128；`TriggerName` 长度 1~128，以英文字母或下划线（`_`）开头，可包含数字、英文字母、短划线（`-`）和下划线。

在官方类型页列出的核心输入中，仅 `TriggerConfig` 与 `InvocationRole` 允许更新：调整触发规则或事件过滤改 `TriggerConfig`，更换事件源调用角色改 `InvocationRole`。`ServiceName`、`FunctionName`、`TriggerName`、`TriggerType`、`SourceArn` 不允许更新；服务、目标函数、触发器名称、类型或事件源变化时应新建/替换触发器，不要期待修改不可更新字段原地生效。`Fn::GetAtt` 可取 `ServiceName`、`FunctionName`、`TriggerId`、`TriggerName`、`UrlInternet`、`UrlIntranet`；需要资源标识时取 `TriggerId`，只输出名称时用 `TriggerName`。

## 易错边界

- 只给 `FunctionName` 不给 `ServiceName`，或把 FC3 的单函数定位写法搬到旧版，均不满足旧版依赖。
- 非 timer/http 类型漏写 `InvocationRole` 或 `SourceArn`，或把函数执行角色当事件源角色，是常见结构错误。
- `TriggerConfig` 字段名、大小写和层级随类型变化；先确定 `TriggerType`，再按官方类型页核对配置对象。
- `http` 与其他触发器并存，或在函数创建后补建，违反官方限制；应重新评估函数创建方式或入口设计。
- 事件源、角色、函数是否存在及授权结果属账号侧事实，需由部署方在目标账号核实。
