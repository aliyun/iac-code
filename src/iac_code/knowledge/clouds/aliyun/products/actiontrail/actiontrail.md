# 操作审计（ActionTrail）

操作审计（ActionTrail）是阿里云的云账号资源操作记录查询与投递服务：记录经控制台、OpenAPI、开发者工具对云资源的操作，用于安全分析、资源变更追踪与合规审计。默认仅为每个账号保存最近 90 天的管控事件（支持在线查询与下载）；数据事件默认不采集。需要更长期留存（等保 2.0 要求账户活动至少保存 180 天）或记录数据事件时，须创建跟踪投递到日志服务 SLS 或对象存储 OSS，存储按对应服务计费。来源：[什么是操作审计](https://help.aliyun.com/zh/actiontrail/product-overview/what-is-actiontrail)。

## 核心选型

- 仅查询最近 90 天管控事件：开箱即用，无需创建跟踪。
- 长期留存、数据事件记录、投递后检索分析：创建跟踪，ROS 类型为 `ALIYUN::ACTIONTRAIL::Trail`。
- 投递目标：OSS（文件形式，适合归档与生命周期管理）或 SLS（日志形式，适合检索、SQL 分析与报警），可只用其一或同时投递。
- 只启停既有跟踪的日志记录（含模板外手工创建的跟踪）：用 `ALIYUN::ACTIONTRAIL::TrailLogging`，它不创建跟踪。
- 接管账号中已手工创建、正在投递的跟踪并调整配置：先读[接管已有跟踪与配置变更](knowledge://clouds/aliyun/products/actiontrail/trail-migration.md)。模板里直接用既有同名 `Name` 新建会受账号内唯一性约束，不能视为“接管”。

| ROS 类型 | 用途 | 必填属性 | 可用输出（`Fn::GetAtt`） |
| --- | --- | --- | --- |
| `ALIYUN::ACTIONTRAIL::Trail` | 创建跟踪，定义事件读写类型与投递目标（OSS/SLS） | `Name` | `Name` |
| `ALIYUN::ACTIONTRAIL::TrailLogging` | 对已存在的跟踪启用/停用日志记录，本身不创建跟踪 | `Enable`、`Name` | `IsLogging`、`LatestDeliveryError`、`LatestDeliveryTime`、`StartLoggingTime`、`StopLoggingTime` |

## 关键约束（选型与变更前必读）

依据[官方 Trail 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail)：

- `Name` 必填、**不允许更新**、同一阿里云账号内唯一：接管既有同名跟踪不能直接同名创建；改变 `Name` 引用的参数（更换 `Ref` 目标）若使解析值变化，同样按名称变更处理。涉及名称的变更须先核实影响，见[迁移专题](knowledge://clouds/aliyun/products/actiontrail/trail-migration.md)。
- `OssBucketName` 与 `SlsProjectArn` 至少指定其一：单独看均可选，投递目标整体不可缺省。
- 投递目标须预先创建：OSS 存储空间已创建；SLS 的 Project 与 LogStore 已创建，且 LogStore 必须命名为 `actiontrail_<跟踪名称>`。
- `EventRW`、`OssBucketName`、`OssKeyPrefix`、`RoleName`、`SlsProjectArn`、`SlsWriteRoleArn` 允许更新，可经栈更新调整；逐项变更影响与连续性保护见迁移专题。

## 资源指引

### ALIYUN::ACTIONTRAIL::Trail

创建跟踪，把事件投递到 OSS 或 SLS。必填项、唯一性、条件必填与允许更新性见上文“关键约束”。属性均直接位于 `Properties` 下，为标量字段，无嵌套配置对象，不得凭 API/SDK 参数推断层级；`EventRW` 默认只投递写事件，需要读事件时显式设置（取值与命名细节见配置专题）。

- 属性取值、命名与角色口径差异、投递目标准备、离线校验清单：[配置跟踪与启停日志](knowledge://clouds/aliyun/products/actiontrail/trail-setup.md)。
- 接管既有同名跟踪、切换投递目标的前置检查、不可更新属性的变更流程与审计连续性：[接管已有跟踪与配置变更](knowledge://clouds/aliyun/products/actiontrail/trail-migration.md)。
- 完整属性表与允许更新性：[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail#concept-266635)。

### ALIYUN::ACTIONTRAIL::TrailLogging

对已存在的跟踪启用或停用日志记录，本身不创建跟踪。必填 `Enable`（boolean，`true` 启用、`false` 停止）与 `Name`（目标跟踪名称），属性均直接位于 `Properties` 下。输出属性（见上表）为运行时数据，须在线查询，用于核对启停状态与投递健康。

依赖顺序：`Name` 必须指向已存在的跟踪。同栈创建时用 `Fn::GetAtt` 取 `Trail` 的 `Name` 输出，引用本身建立隐式依赖（跟踪先创建、后启用日志）；跟踪在模板之外时，经已声明参数用 `Ref` 传入其名称，并在部署前确认跟踪已存在——存在性无法离线校验，不臆造其已存在。两个资源共享同一名称参数时，用资源级 `DependsOn` 保证跟踪先就绪。`TrailLogging` 可单独用于启停云端已有跟踪，不要求同栈声明 `Trail`。停用（`Enable: false`）期间事件不再投递到目标，长期留存出现缺口；启停与变更期间的连续性核对清单见[接管已有跟踪与配置变更](knowledge://clouds/aliyun/products/actiontrail/trail-migration.md)，依赖写法与校验细节见[配置跟踪与启停日志](knowledge://clouds/aliyun/products/actiontrail/trail-setup.md)。完整定义见[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-traillogging#concept-266645)。

## 易错边界

- 以为模板里写既有同名 `Name` 就能接管手工跟踪：官方未确认该行为，先走迁移专题的冲突规避路径。
- `TrailLogging.Name` 与目标跟踪名称不一致，或跟踪尚未创建。
- 投递目标是否真实存在、角色是否具备写入权限属运行时前提，离线校验不宣称已验证。
- 提交栈更新前不核对变更集，可能误删或误替换栈内其他既有资源；既有资源保护清单见[接管已有跟踪与配置变更](knowledge://clouds/aliyun/products/actiontrail/trail-migration.md)。

## 导航与查询入口

- 产品知识与专题导航：[knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 原生模板最佳实践（函数、条件部署、Outputs）：[knowledge://clouds/aliyun/products/ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（AssociationProperty、Label、分组）：[knowledge://clouds/aliyun/products/ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)

属性、枚举或取值范围不确定时，用 ROS `GetResourceType`（`ResourceType` 传对应类型名）或官方资源文档核实；离线摘录被截断或口径不一致时标注未确认项，不凭记忆臆造字段。云端库存、权限与部署结果不在本页验证范围内。

## 官方来源

- 产品概述：https://help.aliyun.com/zh/actiontrail/product-overview/what-is-actiontrail
- `ALIYUN::ACTIONTRAIL::Trail`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail
- `ALIYUN::ACTIONTRAIL::TrailLogging`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-traillogging
