# 创建解析转发规则（ALIYUN::PVTZ::Rule）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

需要把 VPC 内命中某域名的 DNS 查询转发到外部 DNS 系统（IDC 自建 DNS、第三方解析服务），且转发配置要随资源栈创建和更新维护时，创建转发规则。规则只定义“转发哪个域名、经哪个端点、发往哪些 IP:端口”；出站终端节点与 VPC 生效范围是独立对象，不由本资源一并创建。规则已存在、只需读取属性时改用[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)，不要重复创建。

## 依赖与创建顺序

1. **出站终端节点先就绪**：`EndpointId` 指向已有出站终端节点。按[产品指南](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)，创建端点需指定：出站 VPC（所有出站 DNS 查询流量经此 VPC 转发）；安全组（出方向 53 端口须放行，入向规则不影响转发，仅支持非托管安全组）；出站流量源 IP（可用区子网内未被占用的 IP，至少 2 个、建议分布在不同可用区，最多 6 个；不填则系统自动分配）。端点对应的 ROS 资源类型未在本页核实，先查官方资源目录或 `GetResourceType`。
2. **创建转发规则**：五个输入属性 `EndpointId`（String）、`ForwardIp`（List）、`RuleName`（String）、`Type`（String）、`ZoneName`（String）全部必填，创建时逐项显式写入，缺少任一项无法通过模板校验；[资源摘要](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)未列出其他可选属性，不得凭输出属性名（如 `Vpcs`）推断额外输入；`RuleId` 只是数据源的查询输入，不属于本资源。`Type` 唯一合法取值为 `OUTBOUND`（将 DNS 流量转发至一个或多个外部 IP 地址），即使经参数传入也须满足该枚举。同栈前置资源的引用与排序规则见主入口“核心选型”。
3. **设置生效范围**：规则须绑定 VPC 才生效，支持关联同账号和跨账号 VPC，端点须与关联 VPC 同地域（见主入口“关键约束”）。生效范围也可选择已部署解析器的自建 DNS 集群，此时产品指南说明无需配置出站终端节点；但 ROS 资源目录摘要中 `EndpointId` 为必填，本页覆盖 VPC 内网生效模式，自建集群模式的编排支持先查官方资源定义或 `GetResourceType`。资源摘要未列出 VPC 绑定输入属性（`Vpcs` 只是输出，不得当作可写输入），生效范围对应的编排资源或 API 须另行核实。

## 配置判断

- `ForwardIp`：转发目标列表，每项为对象，包含必填的 `Ip`（String）与 `Port`（Integer）。常见示例（完整定义见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)）：

  ```json
  "ForwardIp": [{"Ip": "192.0.2.53", "Port": 53}]
  ```

  [产品指南](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)对目标的限制：最多 6 个，支持私网与公网 IP；`100.100.2.136~100.100.2.138`、`100.100.2.116~100.100.2.118` 为系统预留地址，不可配置为目标；目标为公网 IP 时，需为出站 VPC 开通 NAT 网关并配置 SNAT（见 [UpdateResolverRule](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-updateresolverrule)）；出站 VPC 与入站 VPC 为同一 VPC 时，转发规则中的外部 DNS IP 不能与入站终端节点服务 IP 相同。经 Json 参数整体传入时保持对象列表结构，不要压成字符串。
- `ZoneName`：需要转发的域名。支持根域（输入 `.`）、顶级域（如 `com`、`cn`、`top`）与完整域名；解析请求同时命中多个转发域名时，最长域名匹配优先生效。不同规则关联同一 VPC 时，转发域名不允许相同；与内网域名解析设置相同生效范围时，转发域名可以相同，但关联 VPC 内的解析请求由内网域名解析优先处理。
- `RuleName`：按业务含义命名。
- 条件化创建：按开关决定规则是否创建时，资源与引用其输出的 `Output` 使用同一 `Condition`（通用规则见主入口“核心选型”）。

## 变更与删除

- [产品指南](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)明确：转发规则一旦创建，不允许修改规则类型、转发域名、出站终端节点；[ROS 资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)的“允许更新”列对 `ZoneName`、`Type`、`EndpointId` 亦为否。需要调整时先添加一条新规则再删除旧规则，评估变更影响时按资源替换对待，迁移流程见下文“迁移与既有资源保护”；`ForwardIp`（含 `Ip`、`Port`）、`RuleName` 允许更新，可直接改模板原地更新。
- 删除规则前，须先取消该规则绑定的 VPC 关联，再删除转发规则。
- 本资源的 `Fn::GetAtt` 输出与数据源相同，完整列表与 `RuleId` 输入、输出边界见[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“输出与引用”。需要把新建规则的 ID 交给数据源或其他资源时，创建资源的 `Ref` 返回值未在已核实来源中列出，先经官方文档或 `GetResourceType` 确认后再写引用。

## 迁移与既有资源保护

场景：转发规则已在控制台手工创建、正承载混合云解析，要纳入资源栈管理。同一规则不要再声明为 `ALIYUN::PVTZ::Rule` 新建：该类型只创建新规则、不接管存量，且同 VPC 内转发域名唯一（见上文 `ZoneName`），重复声明会冲突或冗余。按需求选路径：

- **只需读取存量属性**：用 `DATASOURCE::PVTZ::Rule` 只读复用，规则归属不变，见[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)。
- **需要栈全生命周期管理**：应经资源导入纳管而非重新创建，但导入按资源类型逐个支持，先按下节核实；当前不支持时走下文“先建新→切换→再下线”的替代流程，不要退回重复新建。

### 先核实资源导入支持范围

- [官方支持列表](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)的 PrivateZone 节当前只列出 `ALIYUN::PVTZ::Zone`，未列出 `ALIYUN::PVTZ::Rule`（2026-12 核对），即存量转发规则目前不能经资源导入纳管。[资源纳管场景](https://help.aliyun.com/zh/ros/user-guide/use-a-scenario-to-manage-resources)批量纳管最终以资源导入方式创建栈，受同一列表约束；其“资源删除策略”选“删除”时，删栈会默认删除原有资源，承载生产解析的规则须谨慎选择。列表随版本更新，写导入模板前先复查，未确认支持前不得假设可纳管。
- 类型在列时的导入流程与前置条件（[将现有资源导入资源栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)、[使用现有资源创建资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-stack-by-importing-an-existing-resource)）：待导入资源须真实存在且可按标识符属性定位，模板属性与实际配置一致；对目标栈（可为空栈）执行“导入资源”，模板完整描述该资源（五个必填输入见上文）；标识符属性按[官方方法](https://help.aliyun.com/zh/ros/user-guide/obtain-a-resource-identifier-property-for-resource-import)经 `GetResourceTypeTemplate` 取类型模板、再查 `GetTemplateSummary` 返回的 `ResourceIdentifierSummaries.ResourceIdentifiers`，不凭属性名猜测；模板中的资源必须包含 `DeletionPolicy`，否则导入不成功，官方示例设为 `Retain` 并提示务必设置以防误删；最后创建并执行“资源导入”类型更改集完成导入，执行前确认更改集只纳管目标规则、不新增或删除其他资源。导入后建议做偏差检测，确认模板与实际配置匹配。

### 保留保护：DeletionPolicy

- `DeletionPolicy` 声明在资源对象内、与 `Type`/`Properties` 同级。[Resources 语法](https://help.aliyun.com/zh/ros/user-guide/resources)：`Delete` 在从栈移除资源（含删栈）的同时删除资源本身；`Retain` 仅移出栈、保留资源本身。不设置时默认按 `Delete` 处理（[移除资源指南](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)明确不设置删除策略即默认删除），官方建议设为 `Retain` 防误删。
- 调用 `DeleteStack` 时：`Retain` 的资源不论是否列入 `RetainResources` 都会保留；`Delete` 的资源由 `RetainResources` 决定是否保留（同 Resources 语法页）。
- 对承载生产解析的规则显式声明保留保护，最短片段（`Properties` 按上文必填输入填写）：

  ```yaml
  ForwardRule:
    Type: ALIYUN::PVTZ::Rule
    DeletionPolicy: Retain
  ```

### 替换更新与不可更新字段

- 改字段前先分类：`ForwardIp`（含 `Ip`、`Port`）、`RuleName` 可原地改模板；`ZoneName`、`Type`、`EndpointId` 属替换（见上文“变更与删除”），须按 ROS 更新语义确认影响，不能当原地修改。
- 替换更新由 [UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack) 的 `ReplacementOption` 控制：默认 `Disabled` 不允许替换；`Enabled` 允许替换，[替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)删除资源后重新创建、物理 ID 变化；修改更新优先于替换更新。Resources 语法页未列出 `UpdateReplacePolicy`，不要照搬 CloudFormation 的 `UpdateReplacePolicy: Retain` 写法；替换更新时 `DeletionPolicy: Retain` 是否保留旧物理资源，已核实来源未说明，不要依赖。改动前用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览本次更新会删除或替换哪些资源，确认后再执行。
- 不要对仍在生效的旧规则做替换更新：替换会删除旧规则，VPC 生效范围随之丢失，内网解析中断；改不可更新字段走下文替代流程。

### 替代迁移流程：先建新→切换→再下线

1. **建新**：栈内用新的逻辑 ID 创建新规则（新的 `RuleName` 与目标配置），与旧规则并存，显式 `DeletionPolicy: Retain` 防误删。
2. **切换生效范围**：新旧规则 `ZoneName` 不同时，可先关联新规则再解绑旧规则，利用最长域名匹配平滑切换；`ZoneName` 相同时受“同 VPC 同转发域名唯一”限制（见上文 `ZoneName`），须先解绑旧规则在该 VPC 的关联再关联新规则，存在短暂切换窗口，安排在变更窗口执行。生效范围的编排资源或 API 须另行核实（见“依赖与创建顺序”）。
3. **验证**：确认 VPC 内解析请求已命中新规则（命中多个转发域名时最长域名匹配优先，见上文 `ZoneName`），再进入下线。
4. **下线旧规则**：先解绑其全部 VPC 关联再删除（见上文“变更与删除”）；旧规则若在其他栈中，先把其 `DeletionPolicy` 改为 `Retain` 再从栈中移除，随后按计划经控制台/API 删除。

## 易错边界

- 目标 IP 使用系统预留段、超过 6 个目标，都会导致创建失败；端点与生效 VPC 的地域一致性要求见主入口“关键约束”。
- 规则建好但未设置生效范围时，VPC 内不会生效；排查“规则存在但不转发”，先核对生效范围是否包含目标 VPC。
- 与内网域名解析同域名、同生效范围时，转发规则不会接管该域名在关联 VPC 内的解析；排查“转发不生效”，先核对是否被内网域名解析优先应答（见上文 `ZoneName` 说明）。
- `ForwardIp`、`Vpcs` 的层级结构以官方 schema 为准，不凭字段名或 API/SDK 参数推断 ROS 层级。
