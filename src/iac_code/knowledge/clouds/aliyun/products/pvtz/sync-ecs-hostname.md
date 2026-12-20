# 同步 ECS 主机名生成内网解析记录（ALIYUN::PVTZ::SyncEcsHost）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。本页只处理主机名同步任务的选型、地域清单、开关状态与引用边界；转发规则的新建、查询与条件化二选一仍按入口与既有专题，不在此改变。

## 何时采用

`ALIYUN::PVTZ::SyncEcsHost` 用于**新增主机名同步任务**：把所选地域 ECS 实例的主机名维护成目标内网域名下的解析记录，供 VPC 内按主机名互访（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost)、[产品操作指南](https://help.aliyun.com/zh/dns/pvtz-ecs-host-name-generates-intranet-resolution-records)）。

- **选同步任务**：多地域 ECS 需按内网主机名互访，实例随伸缩、替换频繁变化，希望解析记录跟随主机名自动维护，而不是逐台手工增删记录。
- **选手工解析记录**：记录值固定、目标不是 ECS 主机名（自定义 IP、其他资源），或需要精确控制单条记录的内容与生命周期。同步任务只覆盖主机名记录，域名内其他记录仍走记录管理；记录管理的资源类型查官方资源目录或 `GetResourceType`。
- **与转发规则区分**：把命中域名的 DNS 请求转发到外部 DNS 系统是另一能力（`ALIYUN::PVTZ::Rule`，见入口），同步任务不做转发，两者的输入与输出互不通用。
- **按环境决定是否启用**：同一模板用条件控制是否创建任务，任务自身仍必须写 `Status`；“条件不命中”“任务 `OFF`”“任务 `ON`”是三种不同状态，见下文。

## 依赖与前提

1. **目标域名先存在**：`ZoneId`（String）必填且**不允许更新**，任务必须绑定既有内网域名。经参数传入时存在性由调用方保证；同栈先建域名时用 `Ref` 引用其 ID 推导顺序（域名资源类型查官方资源目录）。换绑域名见下文“地域清单合法性与更新决策”。
2. **生效范围靠域名关联 VPC**：本资源没有 VPC 绑定输入，建任务不会自动把域名关联到 ECS 所在 VPC；解析生效取决于域名已有 VPC 关联（生效范围），多地域同步不替代它，关联操作见[产品操作指南](https://help.aliyun.com/zh/dns/pvtz-ecs-host-name-generates-intranet-resolution-records)的生效范围设置。
3. **跨账号同步另有产品侧前提**：跨账号指把 ECS 归属账号（远端）的主机名同步到 Zone 归属账号（本账号）的域名下。按[跨账号同步ECS主机名](https://help.aliyun.com/zh/dns/pvtz-synchronization-of-ecs-hostnames-across-accounts)：①本账号须先关联远端账号，账号关联按跨账号关联VPC完成；②远端账号先配置 RAM 角色，附加 `AliyunECSReadOnlyAccess`，并把信任策略 `Service` 由 `ecs.aliyuncs.com` 改为本账号的 `Uid@pvtz.aliyuncs.com`，未配置则无法跨账号同步。ROS 只写 `Regions[].UserId`，不创建 RAM 角色或账号关联；前提未就绪时不要靠改 `UserId` 试探。角色命名与其余控制台步骤以该说明为准。

## 配置判断

- **必填三件套**：`ZoneId`、`Status`、`Regions` 均必填，创建时全部显式写入，缺一不可。
- **属性名以资源定义为准**：可写属性是 `Regions`，没有 `EcsRegions`；查询/更新 API 的地域字段另作 `EcsRegions`/`Region`（`DescribeSyncEcsHostTask` 返回前者、`UpdateSyncEcsHostTask` 用后者），勿据此改 ROS 属性名或按控制台文案推断。
- **`Regions`**：对象列表，经 Json 参数整体传入时保持对象列表结构，不要传空数组、字符串、单个对象或把子字段提升到顶层；长度、子字段与更新判定见下节“地域清单合法性与更新决策”。常见示例（同账号单地域；完整定义见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost)）：

  ```json
  "Regions": [{"RegionId": "cn-hangzhou"}]
  ```

- **`UserId` 只用于跨账号**：仅在跨账号同步场景，在对应地域项填该地域 ECS 归属账号（远端账号）的用户 ID；同账号同步不填，也不要拿它替代 `RegionId` 或当业务开关。
- **`Status`**：String，必填、允许更新，取值只有 `ON`（开启）/`OFF`（关闭）；开关切换是原地更新，不触发替换。
- **属性约束不等于参数元数据**：`ON`/`OFF` 是资源属性自身的取值约束，由资源定义与服务端校验保证，参数侧按属性类型选 `String`。`AllowedValues` 只写调用方明确指定的取值限制，明确要求把属性约束落实到参数时才按官方枚举写；“补齐必填属性/类型遵循资源定义”不等于自动复制枚举。必填性用无 `Default` 表达，`Required` 未要求时不写（见主入口）。多写未要求的参数字段与漏写同样输入不符（[ROS Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。转发规则 `Type` 的 `OUTBOUND` 同理，见[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。

## 地域清单合法性与更新决策

条件命中后提交多地域同步、随后调整同步范围时：先查清单准入，再判定原地更新还是另建。

- **准入规则（可检查）**：`Regions` 为 1–500 项对象列表，每项必含 `RegionId`（String，必填、允许更新）；`UserId`（String，可选、允许更新）仅跨账号填写。空清单 `[]` 不满足最小长度 1，不是有效启用；超 500 项、项内只写 `UserId` 缺 `RegionId` 均不合法；条件命中或 `Status` 为 `ON` 不放宽准入。清单合法不代表跨账号生效，前提见“依赖与前提”。
- **不用空清单表达未启用**：不引入任务用 `Condition` 不命中；暂停同步保留配置用 `Status: OFF`，语义见“三种状态”。
- **调整同步范围是原地更新**：`Regions` 与项内 `RegionId`、`UserId` 均允许更新；增减地域或改用户标识是更新既有任务配置，不是另建，更新后按新清单同步。
- **换绑域名须另建/替换**：`ZoneId` 不允许更新，不能原地改绑其他域名；按新任务（新 `ZoneId`）创建并替换/删除旧任务，记录去留先按“三种状态”核对。
- **更新前核对**：新增地域仍依赖域名已有 VPC 生效范围；跨账号新增地域的远端账号授权先就绪。空清单、超限、缺 `RegionId` 属提交前结构错误，修正清单后再提交，勿原样重试。

## 三种状态：任务 ON、任务 OFF、条件不命中

- **任务 `ON`**：任务存在且开启，按 `Regions` 所选地域把 ECS 主机名维护为主机名记录。产品侧开启后每隔 1 分钟自动读取所选地域的 ECS 主机名并更新 DNS 记录，默认覆盖所选地域全部 ECS 主机名，可在控制台移除不使用主机名记录的主机（[产品操作指南](https://help.aliyun.com/zh/dns/pvtz-ecs-host-name-generates-intranet-resolution-records)）；同步周期与逐主机剔除属产品/控制台侧行为，ROS 资源定义未提供对应可写输入。是否真正生效仍取决于域名的 VPC 关联、地域项是否正确、跨账号授权是否就绪。
- **任务 `OFF`**：任务实体与配置仍在（资源仍在栈内），同步关闭、不再按 `ON` 语义更新记录；恢复同步把 `Status` 更新为 `ON`。**关闭后已生成记录的保留、清理还是可解析性，资源定义、[产品指南](https://help.aliyun.com/zh/dns/pvtz-ecs-host-name-generates-intranet-resolution-records)与任务 API 均未明确**，勿假定“OFF=删除记录”或“OFF=记录永久保留”。核对：先用 [DescribeSyncEcsHostTask](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-describesyncecshosttask) 确认任务 `Status`/`Regions`，再用 [DescribeZoneRecords](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-describezonerecords)（`Tag` 取值 `ecs`）核对主机名记录列表并比较变更前后；仍无官方语义按未确认处理，勿据此设计清理流程。
- **条件不命中不建任务**：任务实体与同步配置都不存在，也不产生该资源的属性输出。栈更新中条件由真变假时资源被删除、任务被移除，与 `OFF` 保留任务实体不同；删除任务对存量记录的影响同样未核实，按 `OFF` 的记录核对入口确认。条件不命中也不等于关闭栈外已有任务——本栈不管理栈外任务，要接管既有任务先确认接管方式。
- **选型含义**：暂停保留配置用 `OFF`（原地更新），环境不引入用 `Condition` 不创建资源，两者都勿指望自动清理记录。单条件开关的条件挂载见下节，本页已覆盖；[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)面向转发规则新建/复用二选一，同步开关不必读。

## 无输出与下游引用

- **`Fn::GetAtt` 无返回值**（官方“返回值”为无）：输出与下游资源不得引用它的属性，不要写 `Fn::GetAtt` 取 `ZoneId`、`Status`、`Regions`，也不要臆造任务 ID 等属性名。
- **无 `Fn::GetAtt` 不等于不能 `Ref`**：需要引用资源自身时直接 `Ref` 资源逻辑 ID（[ROS Ref](https://help.aliyun.com/zh/ros/user-guide/ref)）；调用方要求输出直接引用该资源时，不要改写成 `Ref` 输入参数，也不要套用转发规则的 `Fn::GetAtt`。`Ref` 的返回值官方资源页未列出，勿当作域名 ID、任务 ID 等业务标识；下游需要域名、地域或开关时引用原始参数、同栈域名资源或条件参数本身。
- 不要套用转发规则的双分支范式：用 `Fn::If` 合并两分支同名 `Fn::GetAtt` 属性以“两分支都有输出”为前提，本资源没有属性可合并。任务挂条件时，引用它的输出挂同一条件，避免未命中分支引用未创建资源。

## 易错边界与核对顺序

- **输入不符时**：先核对资源类型与调用方明确绑定——`ZoneId` 指向目标域名（不是业务开关或其他对象 ID）、`Status` 独立绑定且仅 `ON`/`OFF`、`Regions` 按“地域清单合法性与更新决策”准入、`UserId` 只在跨账号地域项出现；环境/业务开关参数只决定条件，不替代这三项必填属性。再核对参数命名与字段有无多写/漏写（必填性、`AllowedValues` 按调用方要求），最后核对下游引用是否误用另一资源输入。
- **类型或输出报错时**：区分创建资源与只读查询——本资源无 `Fn::GetAtt` 输出，转发规则的八项输出见入口“关键约束”，勿把另一资源输入/输出混用到同步任务。
- 已核实字段直接采用；未覆盖的嵌套结构、`Ref` 返回值与其他 PVTZ 资源查官方资源定义或 `GetResourceType`。

## 官方资料

- [ALIYUN::PVTZ::SyncEcsHost 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-syncecshost)：用途、必填项与允许更新列、`Regions` 长度与子字段、`ON`/`OFF`、`Fn::GetAtt` 无返回值。
- [ECS主机名生成内网解析记录](https://help.aliyun.com/zh/dns/pvtz-ecs-host-name-generates-intranet-resolution-records)：同步周期（每隔 1 分钟）、默认覆盖所选地域全部 ECS 主机名、控制台移除个别主机、域名关联 VPC；未说明关闭后存量记录去留。
- [跨账号同步ECS主机名](https://help.aliyun.com/zh/dns/pvtz-synchronization-of-ecs-hostnames-across-accounts)：账号关联（按跨账号关联VPC）与 RAM 角色、信任策略前提。
- [DescribeSyncEcsHostTask](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-describesyncecshosttask) / [DescribeZoneRecords](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-describezonerecords)：任务状态/地域与主机名记录列表（`Tag` 取值 `ecs`）的核实入口；均未说明 OFF/删除对存量记录的影响。
- [UpdateSyncEcsHostTask](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-updatesyncecshosttask)：更新任务请求的地域字段为 `Region`，未说明关闭后记录去留；勿据此把 ROS 属性 `Regions` 改名。
