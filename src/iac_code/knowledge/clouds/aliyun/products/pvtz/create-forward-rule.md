# 创建解析转发规则（ALIYUN::PVTZ::Rule）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

需要把 VPC 内命中某域名的 DNS 查询转发到外部 DNS 系统（IDC 自建 DNS、第三方解析服务），且转发配置要随资源栈创建和更新维护时，创建转发规则。规则只定义“转发哪个域名、经哪个端点、发往哪些 IP:端口”；出站终端节点与 VPC 生效范围是独立对象，不由本资源一并创建。规则已存在、只需读取属性时改用[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)，不要重复创建。同一模板需按环境条件在新建与复用间二选一时，互斥条件与下游 `Fn::If` 合并见[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)。

## 依赖与创建顺序

1. **出站终端节点先就绪**：`EndpointId` 指向已有出站终端节点。按[产品指南](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)，创建端点需指定：出站 VPC（所有出站 DNS 查询流量经此 VPC 转发）；安全组（出方向 53 端口须放行，入向规则不影响转发，仅支持非托管安全组）；出站流量源 IP（可用区子网内未被占用的 IP，至少 2 个、建议分布在不同可用区，最多 6 个；不填则系统自动分配）。端点对应的 ROS 资源类型未在本页核实，先查官方资源目录或 `GetResourceType`。
2. **创建转发规则**：五个必填属性全部显式写入，参数类型与必填性表达见主入口“关键约束”；同栈前置资源用 `Ref`/`Fn::GetAtt` 推导顺序，无引用关系时用 `DependsOn`（[ROS 模板编写与资源依赖](https://help.aliyun.com/zh/ros/user-guide/template/)）。
3. **设置生效范围**：规则须绑定 VPC 才生效，支持关联同账号和跨账号 VPC。生效范围也可选择已部署解析器的自建 DNS 集群，此时产品指南说明无需配置出站终端节点；但 ROS 资源目录摘要中 `EndpointId` 为必填，本页覆盖 VPC 内网生效模式，自建集群模式的编排支持先查官方资源定义或 `GetResourceType`。资源摘要未列出 VPC 绑定输入属性（`Vpcs` 只是输出），生效范围对应的编排资源或 API 须另行核实。

## 配置判断

- `ForwardIp`：转发目标列表，每项为对象，包含必填的 `Ip`（String）与 `Port`（Integer）。常见示例（完整定义见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)）：

  ```json
  "ForwardIp": [{"Ip": "192.0.2.53", "Port": 53}]
  ```

  [产品指南](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)对目标的限制：最多 6 个，支持私网与公网 IP；`100.100.2.136~100.100.2.138`、`100.100.2.116~100.100.2.118` 为系统预留地址，不可配置为目标；目标为公网 IP 时，需为出站 VPC 开通 NAT 网关并配置 SNAT（见 [UpdateResolverRule](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-updateresolverrule)）；出站 VPC 与入站 VPC 为同一 VPC 时，转发规则中的外部 DNS IP 不能与入站终端节点服务 IP 相同。违反目标限制会导致创建失败。经 Json 参数整体传入时保持对象列表结构，不要压成字符串；`ForwardIp`、`Vpcs` 的层级结构以官方 schema 为准，不凭字段名或 API/SDK 参数推断 ROS 层级。
- `ZoneName`：需要转发的域名。支持根域（输入 `.`）、顶级域（如 `com`、`cn`、`top`）与完整域名；解析请求同时命中多个转发域名时，最长域名匹配优先生效。不同规则关联同一 VPC 时，转发域名不允许相同；与内网域名解析设置相同生效范围时，转发域名可以相同，但关联 VPC 内的解析请求由内网域名解析优先处理。
- `RuleName`：按业务含义命名。
- **外部输入与业务取值限制分开判定**：调用方要求必填属性逐项经外部输入时，五个必填属性均建无 `Default` 参数并逐项 `Ref`；未点名参数名用“逻辑 ID+属性原名”，类型跟随资源定义（整数用 Number、对象及列表用 Json）。调用方点名“只允许…”的业务取值限制写入该参数 `AllowedValues`（按点名顺序），候选值只有一个也照此参数化：如点名 `Type` 只允许 `OUTBOUND`，属性仍引用参数、白名单只有该值，不要因资源 schema 已枚举而折叠成字面量。仅当 `OUTBOUND` 只是资源 schema 自带约束、调用方未限定业务输入时，才可直接写字面量且不复制参数白名单。参数元数据仍按主入口“关键约束”，不要补 `Required` 等未点名字段（[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- **本资源总是新增规则**：没有 `RuleId`、`RefreshOptions` 输入（二者为数据源独有，见主入口“关键约束”），写入会被判为不支持的属性；填既有规则 ID 也不能接管栈外规则，分支切换语义见[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)“复用不接管既有规则生命周期”。

## 变更与删除

- **先分清替换与迁出**：改不可更新属性触发的替换会另建一条新规则（新 ID），旧规则去留须按保留策略与替换语义用更改集核实；迁出栈管理是用 `DeletionPolicy: Retain` 保留同一条现网规则、只解除本栈维护，不产生新规则。Rule 当前未列入[导入支持清单](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)，迁出后按“`Retain` 保留 + 数据源复用”或交由栈外流程维护（核实与操作见[管理模式切换专题](knowledge://clouds/aliyun/products/pvtz/switch-rule-management.md)）。
- [产品指南](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)明确：转发规则一旦创建，不允许修改规则类型、转发域名、出站终端节点；[ROS 资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)的“允许更新”列对 `ZoneName`、`Type`、`EndpointId` 亦为否。需要调整时先添加一条新规则再删除旧规则，评估变更影响时按资源替换对待；`ForwardIp`、`RuleName` 允许更新。
- **替换后须显式改绑数据源**：不可更新属性变更按删除重建（替换）处理，物理 ID 改变（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset) 的 `ReplacementOption`）。数据源按 `RuleId` 绑定具体规则，创建资源替换不会自动改写该 ID；旧规则被删除后，按旧 ID 重查会失败，下游也读不到新规则属性。先确认新规则 ID（官方未列 `Ref` 返回值，见下文），再改绑 `RuleId`（必填、允许更新，[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)），并按 `RefreshOptions` 核对输出是否指向新规则（见[管理模式切换专题](knowledge://clouds/aliyun/products/pvtz/switch-rule-management.md)“改绑 RuleId 与输出重查”）。替换时 `DeletionPolicy: Retain` 是否同样保留旧规则，已核实来源未说明，不要假定旧规则必被保留；先用更改集（含 `ReplacementOption`）核实动作再执行。
- **“先建新再删旧”的冲突与中断窗口**：不同规则关联同一 VPC 时转发域名不允许相同（见“配置判断”），新旧规则同时关联该 VPC 会冲突，须先解绑旧规则的该 VPC 或错开转发域名；解绑会中断该 VPC 内命中该域名的转发，按业务窗口安排。旧规则仍承载转发且要保留时，按[管理模式切换专题](knowledge://clouds/aliyun/products/pvtz/switch-rule-management.md)先设 `DeletionPolicy: Retain` 并用更改集确认，不要把替换当作顺带清理。
- **移出栈或条件翻转的删除风险**：从模板移除创建资源时，`DeletionPolicy` 为 `Delete` 会删除资源本身，`Retain` 才保留；未设置或为 `Delete` 时先显式改为 `Retain` 并执行更新，再移除/切换。官方只说明 `Condition` 为真才创建，未给出更新期翻转为假的结论，须用更改集确认现网规则不被删除。移除前先取得并记录规则 ID，移除后模板不能再 `Ref`/`Fn::GetAtt` 该逻辑 ID（操作见[管理模式切换专题](knowledge://clouds/aliyun/products/pvtz/switch-rule-management.md)“规则 ID 先取得再移除”）。反向迁移、改逻辑 ID/`Count` 引发的删除、导入支持与改绑重查见该专题。
- 删除规则前，须先取消该规则绑定的 VPC 关联，再删除转发规则。
- 输出属性列表见主入口“关键约束”，不含 `RuleId`。需要把新建规则的 ID 交给数据源或其他资源时，官方资源页“返回值”只列 `Fn::GetAtt`、未列 `Ref`；用 `DescribeResolverRules` 取 `Rules[].Id`（见[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“栈外核对现网规则”），或经 `GetResourceType`/控制台确认后再写引用。`Vpcs` 子字段结构未核实，引用前查官方 schema（见“配置判断”）。

## 转发异常的排查顺序

前提：本顺序只处理规则层，须先经[查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“刷新语义与跨层排查”第 1、2 步排除查错对象与栈更新未重查，确认读到目标规则现状后才动规则配置。

按下列顺序核对，命中即停：

1. **生效范围**：先核对生效范围是否包含目标 VPC（绑定要求见「依赖与创建顺序」第 3 步；可结合查询输出 `Vpcs` 核对，子字段以官方 schema 为准）；未绑定时规则存在但不转发，修复动作是补设生效范围。
2. **端点与转发配置**：出站终端节点与关联 VPC 须同地域（见主入口“关键约束”）；端点安全组与出站源 IP 按“依赖与创建顺序”核对；`ForwardIp` 按“配置判断”核对目标限制、系统预留段与公网 SNAT 要求。
3. **域名匹配与优先级**：按“配置判断”的 `ZoneName` 规则核对最长域名匹配、同 VPC 内转发域名是否重复，以及同生效范围下内网域名解析优先应答；被内网解析优先应答时，转发规则不会接管该域名在关联 VPC 内的解析。

**修复边界**：原因未定位前不要改规则字段；改不可修改属性会触发替换（属性可更新性与替换/删除顺序见“变更与删除”）。确认是转发目标本身错误时，才更新允许修改的 `ForwardIp`、`RuleName`。
