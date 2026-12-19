# 云解析 PrivateZone（PVTZ）

云解析 PrivateZone 提供 VPC 内网域名解析：Zone 承载内网权威应答；主机名同步任务按待同步地域列表把 ECS 主机名同步到指定 Zone；转发规则把命中指定域名的请求经出站终端节点送往外部 DNS（IDC 自建或第三方解析），与入站终端节点配合实现混合云互通。字段细节、完整约束与操作边界见同目录专题，需要完整枚举时查官方定义或 `GetResourceType`。

## 核心选型

- **权威还是转发**：自建内网记录用 `ALIYUN::PVTZ::Zone`，VPC 关联是独立资源 `ALIYUN::PVTZ::ZoneVpcBinder`，只建 Zone 不绑定 VPC 不生效；命中域名要交给外部 DNS 才用转发规则。Zone 取值与更新边界见[管理内网权威域名与 VPC 关联](knowledge://clouds/aliyun/products/pvtz/manage-private-zone.md)。
- **主机名同步任务**：由栈新增/维护 ECS 主机名到指定 Zone 的同步任务用 `ALIYUN::PVTZ::SyncEcsHost`（非只读查询）。`Regions` 项内 `RegionId` 必填，`RegionId`/`UserId` 均允许更新；多地域账号归属不一致时，跨账号项须核对并填写该地域归属用户 ID，不能因 `UserId` 官方可选而省略，同账号项不据此强制补值。官方未列 `Fn::GetAtt` 输出，勿把模板校验当同步成功。逐项判定、输入分层排查、字段更新边界、扩容复核与故障排查见[排查 ECS 主机名同步任务](knowledge://clouds/aliyun/products/pvtz/troubleshoot-ecs-host-sync.md)。
- **VPC 绑定集合的更新路径**：`ALIYUN::PVTZ::ZoneVpcBinder` 的 `Vpcs` 列表必填、允许更新（最多 10 个 VPC），但项内 `VpcId`/`RegionId` 与资源级 `ZoneId` 均不允许更新：“列表可更新”不等于“可原地改写既有项”——既有项原样保留的整项增删按列表级更新对待，改写既有项子字段须先核实是替换还是更新失败再选迁移路径。判定步骤、更改集预览时机与 `Fn::If` 引用写法见[绑定与按条件切换 Zone 的 VPC 集合](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)“更新路径判定”“条件作用于绑定列表的判定与写法”。
- **随栈新建还是只读复用**：同一模板按环境或开关在随栈新建 `ALIYUN::PVTZ::Rule` 与只读查询单个既有规则详情的 `DATASOURCE::PVTZ::Rule` 之间二选一；条件互斥且覆盖全部允许取值，下游同名属性用 `Fn::If` 在两支之间取值，详见[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“选型与条件分支判定”。只读复用单个既有规则时，查询输入与返回属性的边界、输出清单与刷新判定都在该专题内，不必再读创建专题；只有要新建、改配置或纳管存量规则时才读[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。
- **复用分支的详情新鲜度**：`DATASOURCE::PVTZ::Rule` 的 `RefreshOptions` 默认 `Never`，栈更新不重新查询，下游引用与输出只是上次读取的快照，不能证明现网配置未变。`RuleId` 不变而规则可能已被栈外修改时，本次更新要让下游引用或输出采用最新端点、转发目标、关联 VPC 等详情就显式设 `Always`；有意沿用旧结果才留默认。两种取值的栈更新行为、选择依据、设置位置与更新后核对项见[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“栈更新时的详情刷新判定”。复用分支已固定、只对存量栈做更新时，该节可独立阅读，不必先读条件分支小节。
- **名称与转发域名的更新分流**：官方[属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)写明 `RuleName` 允许更新、`ZoneName` 不允许更新；存量栈仅改名称是改名不是换域名，应保留原逻辑 ID 原地更新、不新建规则；改转发域名（即使同时改名）触及不可更新字段须按替换迁移，执行前用更改集区分修改与替换，判定与核实步骤见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“名称与转发域名的更新路径判定”。
- **存量规则与修复路径**：存量规则勿重复声明新建，纳管先核实资源导入支持并显式配置 `DeletionPolicy: Retain`。规则不转发或栈更新失败时，先核对 VPC 绑定、端点与 VPC 同地域及目标 IP/端口，再选择修复路径，避免误替换；字段约束、故障分流与迁移流程见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“故障分流与修复路径判定”。
- **依赖与顺序**：规则依赖已有出站终端节点（优先复用）；同栈前置资源用 `Ref`/`Fn::GetAtt` 让 ROS 推导顺序，无引用关系用 `DependsOn`。

## 输入与输出约定

外部输入逐项参数化、下游引用返回值时，先按目标资源核对输入与输出；`ZoneVpcBinder` 的映射与复核见[绑定与按条件切换 Zone 的 VPC 集合](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)“参数化输入与复核”；`SyncEcsHost` 的三属性映射、约束字段的类型适用、参数元数据位置与逐项绑定核对见[排查 ECS 主机名同步任务](knowledge://clouds/aliyun/products/pvtz/troubleshoot-ecs-host-sync.md)“参数化输入与逐项绑定复核”。

- 必填性由“无 `Default`”实现：官方写明创建资源栈时未传入且无默认值会报错；`Required` 仅在前端体现必填效果、不影响参数验证，官方资源示例中也有写 `Required: true` 的写法，故按调用方要求取舍、未要求不补写（[Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 参数类型按目标属性的资源定义映射，Json 参数保持对象或列表结构；下游要读属性时只取该资源 `Fn::GetAtt` 实际列出的属性，不用输入参数顶替。调用方明确指定输出直接 `Ref` 资源逻辑 ID 时按该约束执行（[Ref](https://help.aliyun.com/zh/ros/user-guide/ref)），不擅自改成属性读取，也不把该引用当作已核实的属性返回或云端结果。`Ref` 返回值与未列出的子字段结构查官方 schema 或 `GetResourceType`，不凭字段名推断。
- 同名属性跨资源角色不同：`Vpcs` 在 `ALIYUN::PVTZ::ZoneVpcBinder` 是必填输入，在 `ALIYUN::PVTZ::Rule` 与 `DATASOURCE::PVTZ::Rule` 只是输出；绑定资源认 `ZoneId`，不认 `ZoneName`。

## 相关页面与官方资料

- 属性名、必填性、“允许更新”列与 `Fn::GetAtt` 输出以对应专题所引官方资源定义或 `GetResourceType` 为准；专题标注未核实的项（`Ref` 返回值、输出列表子字段结构、列表项匹配语义等）不凭字段名推断，约束敏感或版本变化时复核出处。
- 条件与函数写法：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)“条件部署”“常用函数”（含 `DependsOn`）；参数必填性、AssociationProperty、分组：[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)；[产品索引](knowledge://clouds/aliyun/products/index.md)。
- 各资源的官方定义链接在对应专题结论旁；产品操作见[内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)。
