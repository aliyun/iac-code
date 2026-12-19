# 云解析 PrivateZone（PVTZ）

云解析 PrivateZone 提供 VPC 内网域名解析：Zone 承载内网权威应答，绑定资源决定它在哪些 VPC 内生效；主机名同步任务把 ECS 主机名写入指定 Zone；转发规则把命中指定域名的请求经出站终端节点送往外部 DNS（IDC 自建或第三方解析），与入站终端节点配合实现混合云互通。字段细节与操作边界在同目录专题，完整枚举查官方资源定义或 `GetResourceType`。

## 核心选型

- **权威还是转发**：VPC 内自建内网记录用 `ALIYUN::PVTZ::Zone`，命中域名要交给外部 DNS 才用转发规则。Zone 取值、`ProxyPattern` 递归解析语义与存量纳管见[管理内网权威域名与 VPC 关联](knowledge://clouds/aliyun/products/pvtz/manage-private-zone.md)。
- **生效范围是独立资源**：`ALIYUN::PVTZ::ZoneVpcBinder` 绑定或解绑 Zone 与专有网络列表，只建 Zone 不绑定 VPC 不生效；它管权威 Zone 的生效范围，不管转发规则。`Vpcs` 必填、最多 10 个，是完整目标状态而非增量；返回 `ZoneId` 与 `Vpcs`。新建、更新与条件切换见[绑定与按条件切换 Zone 的 VPC 集合](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)；接管现网绑定先备齐绑定清单、导入结论、更改集动作与保留对象、切换后复核，见[接管既有 Zone 的 VPC 绑定](knowledge://clouds/aliyun/products/pvtz/migrate-existing-zone-vpc-binding.md)；失效排查见[排查 Zone 的 VPC 绑定失效](knowledge://clouds/aliyun/products/pvtz/troubleshoot-zone-vpc-binding.md)。
- **主机名同步任务**：由栈新增或维护 ECS 主机名到指定 Zone 的同步任务用 `ALIYUN::PVTZ::SyncEcsHost`；它不是只读查询，也不创建 Zone 或绑定 VPC。地域项、跨账号 `UserId` 与同步边界见[排查 ECS 主机名同步任务](knowledge://clouds/aliyun/products/pvtz/troubleshoot-ecs-host-sync.md)。
- **新建还是只读复用转发规则**：随栈新建或改配置用 `ALIYUN::PVTZ::Rule`，依赖已有出站终端节点且端点须与关联 VPC 同地域。只读取单个既有规则详情用 `DATASOURCE::PVTZ::Rule`，`RuleId` 是唯一查询条件。创建、更新与迁移见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)；条件分支、输出引用与详情刷新见[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)。
- **依赖与顺序**：同栈前置资源用 `Ref`/`Fn::GetAtt` 让 ROS 推导顺序，无引用关系才用 `DependsOn`；存量资源勿重复声明新建，纳管先按资源类型核实导入支持并显式 `DeletionPolicy: Retain`（流程见创建专题“迁移与既有资源保护”）。

## 查证与读页顺序

- 入口必读；定位目标 ROS 类型后先读对应专题，再读本页通则；除交叉引用的指定小节外，不为了一个资源通读全部专题。
- 专题已核实的属性、输出与操作结论可直接采用；只有未覆盖字段、版本敏感约束或冲突时，才查官方资源定义或 `GetResourceType`，不凭字段名推断。
- 元数据或官方定义查询临时失败时，重试同一查询一次；仍失败就继续使用已核实结论，并明确说明新增项未核实，不把临时失败当作类型不支持。
- 文中官方链接是出处核对入口，不表示已核实结论必须再发起网页抓取；未核实的项仍按上一条查询。

## 排查顺序与读页选择

先定位再动手：生效范围查栈输出、栈事件与控制台，解析在 VPC 内实测；模板校验不证明云端结果。

- **条件切换或栈更新后部分/全部 VPC 内网解析失效**：先核对选中分支的完整目标列表（含仍须生效的既有 VPC；漏项或空列表按目标状态解绑，不是保持不变）、逐项 `RegionId` 与返回 `Vpcs`，再查记录与递归代理，见[排查 Zone 的 VPC 绑定失效](knowledge://clouds/aliyun/products/pvtz/troubleshoot-zone-vpc-binding.md)“症状分流：分支漏项还是记录缺失”。
- **输入参数、类型或输出报错**：到对应专题逐个 `Ref` 核对调用方明确指定的绑定、其余参数命名与下游引用，勿串用另一资源的输入；创建资源与只读数据源的返回属性分别核对。绑定资源的分流见[绑定排查专题](knowledge://clouds/aliyun/products/pvtz/troubleshoot-zone-vpc-binding.md)“输入或输出报错的分流”。
- **栈更新失败或意外替换**：先按本次目标参数取值创建更改集区分修改、替换与移出栈，再选迁移路径，不原地反复重试（[绑定专题](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)“更新路径判定：增删整项还是改写既有项”、创建专题“替换更新的风险与控制”）。
- **转发规则不转发**：先核对规则关联 VPC、端点与 VPC 同地域、目标 IP 与端口，再选修复路径，见[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“故障分流与修复路径判定”。
- **只读复用详情陈旧**：`DATASOURCE::PVTZ::Rule` 的 `RefreshOptions` 默认 `Never`；要采用现网详情显式设 `Always`（[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“栈更新时的详情刷新判定”）。
- **主机名同步范围或归属不符**：[同步专题](knowledge://clouds/aliyun/products/pvtz/troubleshoot-ecs-host-sync.md)“按地域账号归属逐项判定 UserId”“扩容或修改地域列表时的复核”。

## 输入与输出约定

逐项参数化与下游引用先按目标资源核对：`ZoneVpcBinder` 的映射与复核见绑定专题“参数化输入与复核”“返回值与引用”；`SyncEcsHost` 的三属性映射、约束字段的类型适用与参数元数据位置见同步专题“参数化输入与逐项绑定复核”。

- 必填性只由“无 `Default`”实现：官方写明创建资源栈时未传入且无默认值会报错。`Required` 仅前端展示、不影响参数验证；“必填参数”等措辞不构成对该字段的请求，仅调用方明确点名 `Required` 时才写（[Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 参数 `Type` 按目标属性的数据类型映射：字符串用 String、整数用 Number、对象或列表用 Json（完整取值见 Parameters 语法）。Json 承载对象或列表结构本身，勿压成标量；项内字段与必填性由资源定义决定。
- 环境或开关参数只驱动 `Conditions` 与 `Fn::If`，不直接 `Ref` 进业务属性：开关字符串不符合 `Vpcs` 等列表结构。
- 下游读属性只取该资源 `Fn::GetAtt` 实际列出的属性，不用输入参数顶替。调用方明确指定输出直接 `Ref` 资源逻辑 ID 时按该约束执行（[Ref](https://help.aliyun.com/zh/ros/user-guide/ref)），不擅自改成属性读取，也不把该引用当作已核实的属性返回或云端结果。`Ref` 返回值与未列出的子字段结构查官方 schema 或 `GetResourceType`。
- 同名属性跨资源角色不同：`Vpcs` 在 `ALIYUN::PVTZ::ZoneVpcBinder` 是必填输入，在 `ALIYUN::PVTZ::Rule` 与 `DATASOURCE::PVTZ::Rule` 只是输出；绑定资源认 `ZoneId`，不认 `ZoneName`。

## 相关页面与官方资料

- 属性与输出以专题所引官方资源定义或 `GetResourceType` 为准；专题标注未核实的项（`Ref` 返回值、输出子字段结构、列表项匹配语义等）不凭字段名推断，约束敏感或版本变化时复核出处。
- 条件与函数写法：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)“条件部署”“常用函数”（含 `DependsOn`）；参数必填性、AssociationProperty、分组：[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)；[产品索引](knowledge://clouds/aliyun/products/index.md)。
- 各资源的官方定义链接在对应专题结论旁；产品操作见[内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)。
