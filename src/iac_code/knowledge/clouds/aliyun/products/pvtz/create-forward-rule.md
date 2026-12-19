# 创建解析转发规则（ALIYUN::PVTZ::Rule）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

转发配置要随栈创建、更新维护时用本资源。规则只定义“转发哪个域名、经哪个端点、发往哪些 IP:端口”，不创建出站端点、不设置 VPC 生效范围；与只读复用在同一模板二选一的条件分支判定见[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“选型与条件分支判定”，存量分流与纳管见下文“迁移与既有资源保护”。

## 依赖与创建顺序

1. **出站终端节点先就绪**：`EndpointId` 指向已有出站端点（存在性由调用方保证），其 ROS 类型未核实，查官方资源目录或 `GetResourceType`。[产品指南](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)要求端点指定出站 VPC、安全组（出方向放行 53 端口，入向不影响转发，仅支持非托管安全组）与出站流量源 IP（子网内未占用 IP，2~6 个、建议跨可用区，不填自动分配）。
2. **创建规则**：[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)必填输入五项，逐项显式写入，缺任一项不过校验，未列其他可选输入：`EndpointId`（String）、`ForwardIp`（List）、`RuleName`（String）、`Type`（String）、`ZoneName`（String）。`Type` 唯一合法取值 `OUTBOUND`（转发至外部 IP），schema `AllowedValues: ["OUTBOUND"]`。若模板约定所有外部输入逐项参数化，`Type` 也应映射为无默认值参数，参数 `AllowedValues` 写 `["OUTBOUND"]`，资源属性用 `Ref` 引用；只有模板明确要求固定值时才写字面量。需要“无默认值的必填参数”时只省略 `Default`，不另加 `Required`（官方出处与理由见[入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)“输入与输出约定”）。`Description`/`AssociationProperty` 等描述性字段不构成产品约束，未被明确要求时不补写。
3. **设置生效范围**：规则须绑定 VPC 才生效（同账号/跨账号均可），**端点必须与关联 VPC 同地域**，否则无法正常解析（产品指南）。本资源无 VPC 绑定输入（`Vpcs` 仅为输出，见“返回值与引用”）；生效范围的编排资源或 API 须另行核实，勿误用 `ALIYUN::PVTZ::ZoneVpcBinder`（其 `Vpcs` 绑定权威 Zone，见[管理内网权威域名与 VPC 关联](knowledge://clouds/aliyun/products/pvtz/manage-private-zone.md)）。产品指南另述生效范围可选已部署解析器的自建 DNS 集群（无需出站端点），但 ROS 定义 `EndpointId` 必填；本页覆盖 VPC 内网模式，自建集群模式先查官方定义。

## 配置判断

- `ForwardIp`：目标列表，每项含必填 `Ip`（String）、`Port`（Integer）；经 Json 参数传入时保持对象列表结构，勿压成字符串。常见示例（完整定义见资源定义）：

  ```json
  "ForwardIp": [{"Ip": "192.0.2.53", "Port": 53}]
  ```

  目标限制（[UpdateResolverRule](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-updateresolverrule)）：最多 6 个，支持私网/公网 IP，`100.100.2.136~100.100.2.138`、`100.100.2.116~100.100.2.118` 系统预留不可用；公网目标需出站 VPC 开通 NAT 网关并配 SNAT；出站与入站同 VPC 时外部 DNS IP 不能与入站端点服务 IP 相同。
- `ZoneName`：转发域名，支持根域（`.`）、顶级域（如 `com`、`cn`、`top`）与完整域名，命中多个时最长匹配优先；不同规则关联同一 VPC 时转发域名不可相同；与内网权威解析同生效范围时域名可相同，但 VPC 内请求由内网解析优先应答。

## 名称与转发域名的更新路径判定

适用于存量栈仅改规则名称或改转发域名的更新。官方[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)写明 `RuleName` 必填且允许更新、`ZoneName` 必填且不允许更新；是否迁移只看 `ZoneName` 是否变化，勿把 `RuleName` 变化当作换域名。

- **仅改 `RuleName`**：保留原逻辑 ID 原地更新，不新建规则；执行前按目标参数创建更改集，确认动作是修改而非替换/删除。若预览替换，先核对是否误改 `ZoneName`、`EndpointId`、`Type` 或更换逻辑 ID，修正后再执行。
- **改 `ZoneName`（含同时改名称）**：触及不可更新字段，不能反复普通更新重试，也不能把名称改回当作域名已变；按“迁移与既有资源保护”选择替换或先建后切，更改集确认删除/替换范围与 `ReplacementOption`，生产解析先保留旧规则直至新规则验证。
- **执行后**：核对栈事件与返回的 `RuleName`、`ZoneName`，确认没有意外重建。

## 返回值与引用

`Fn::GetAtt` 八项输出与数据源相同：`CreateTime`、`EndpointId`、`EndpointName`、`ForwardIp`、`RuleName`、`Type`、`Vpcs`、`ZoneName`（资源定义见上文、[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)）；不含 `RuleId`，不得对未列出属性写 `Fn::GetAtt`。取端点 ID（`ForwardRule` 为示例逻辑 ID）：

```json
{"Fn::GetAtt": ["ForwardRule", "EndpointId"]}
```

`Ref` 返回值与 `Vpcs`/`ForwardIp` 子字段结构未在已核实来源给出；需要规则 ID 或子字段时查官方 schema 或 `GetResourceType`，不凭字段名或 API/SDK 参数推断。

## 故障分流与修复路径判定

适用于“规则已创建但 VPC 内域名未按预期转发”和“修正配置时栈更新失败”。先分清生效前提、网络路径与规则字段错误，再选择修复方式；字段更新边界以[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)的“允许更新”列为准。

### 规则存在但不转发

按以下顺序在发起查询的 VPC 侧核对，不要直接删建规则：

1. **生效 VPC**：规则的 VPC 关联是否包含该 VPC。未关联或关联错误时修复绑定关系；`Vpcs` 是输出，不能靠在 `Properties` 中写它补绑定，也不要用权威 Zone 的 `ALIYUN::PVTZ::ZoneVpcBinder` 代替。绑定方式见“依赖与创建顺序”。
2. **端点与地域**：出站端点是否与生效 VPC 同地域，安全组出方向 53、出站源 IP，以及公网目标所需 NAT/SNAT 是否满足[产品指南](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)。先修复端点、绑定或网络前置配置；只有规则确实指向错误的 `EndpointId`、必须换端点时，才走不可更新字段迁移。
3. **目标地址**：逐项核对 `ForwardIp` 的 `Ip`/`Port` 是否指向预期 DNS 服务，是否命中预留地址、数量上限等约束。目标填错只需原地更新 `ForwardIp`，不要替换整条规则。
4. **域名命中与优先级**：核对查询域名是否命中预期 `ZoneName`，以及是否被同域名内网权威解析优先应答。后者应调整权威记录或 Zone 设计，不是规则字段故障；只有 `ZoneName` 本身填错才需替换迁移。

### 创建失败或栈更新失败

- **创建失败**：先按“配置判断”核对目标 IP 是否落在系统预留段、数量是否超上限，以及端点和网络前置条件；修复对应输入或依赖，不盲目改其他字段。
- **只改可更新字段**：按“名称与转发域名的更新路径判定”或 `ForwardIp` 约束原地修正，用更改集确认不发生替换；仅目标错误时删旧建新会无端中断存量解析。目标值校验失败时修改目标值，不改变修复路径。
- **改了不可更新字段**：不能靠反复原地重试修复。按“迁移与既有资源保护”先用更改集确认替换范围并配置保留保护；生产解析优先“先建新→切换→再下线”，并按相同 `ZoneName` 的同 VPC 唯一约束安排切换窗口。确需替换更新时核对 `ReplacementOption`，不要未预览就放开，也不要假定 `Retain` 在替换时必然保留旧资源。
- **修复后**：从原故障 VPC 验证解析，并结合栈事件确认实际变更范围，没有意外替换规则或其他资源。

## 迁移与既有资源保护

本资源只建新规则、不接管存量；存量规则重复声明新建会因同 VPC 转发域名唯一（见“配置判断”）而冲突。纳管应经资源导入，先核实支持范围，不支持走下文替代流程，勿退回重复新建。

字段可更新性与故障修复分流见上文“故障分流与修复路径判定”；不可更新字段按下文替换控制与迁移流程处理。删除规则前先取消其全部 VPC 关联。

### 导入支持范围与流程

- [官方支持列表](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import) PrivateZone 节只列 `ALIYUN::PVTZ::Zone`、未列 `ALIYUN::PVTZ::Rule`（2026-12 核对，写导入模板前复查），存量转发规则目前不能导入纳管。[资源纳管场景](https://help.aliyun.com/zh/ros/user-guide/use-a-scenario-to-manage-resources)批量纳管同受此列表约束，其“资源删除策略”选“删除”时删栈默认删除原资源，生产规则慎选。
- 类型在列时（[导入现有资源](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)、[用现有资源建栈](https://help.aliyun.com/zh/ros/user-guide/create-a-stack-by-importing-an-existing-resource)）：资源须真实存在、模板属性与实际配置一致；标识符属性按[官方方法](https://help.aliyun.com/zh/ros/user-guide/obtain-a-resource-identifier-property-for-resource-import)经 `GetResourceTypeTemplate` 取类型模板、查 `GetTemplateSummary` 的 `ResourceIdentifierSummaries.ResourceIdentifiers`，不凭属性名猜；必须含 `DeletionPolicy` 否则导入不成功（官方示例 `Retain`）；对目标栈（可为空栈）创建并执行“资源导入”更改集，执行前确认只纳管目标规则，导入后做偏差检测。

### 保留保护：DeletionPolicy

- 写在资源对象内、与 `Type`/`Properties` 同级。[Resources 语法](https://help.aliyun.com/zh/ros/user-guide/resources)：`Delete` 移出栈（含删栈）即删资源，`Retain` 只移出栈、保留资源，不设默认 `Delete`（[移除资源指南](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)）；`DeleteStack` 时 `Retain` 资源无论是否列入 `RetainResources` 都保留，`Delete` 资源由 `RetainResources` 决定。
- 承载生产解析的规则显式声明保留保护（`Properties` 按上文必填输入填写）：

  ```yaml
  ForwardRule:
    Type: ALIYUN::PVTZ::Rule
    DeletionPolicy: Retain
  ```

### 替换更新的风险与控制

- [UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack) 的 `ReplacementOption` 默认 `Disabled` 不允许替换；`Enabled` 时[替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)先删后建、物理 ID 变化，修改更新优先于替换。Resources 语法页未列 `UpdateReplacePolicy`，勿照搬 CloudFormation；替换时 `Retain` 是否保留旧物理资源已核实来源未说明，不要依赖。
- 生效中的旧规则被替换删除后 VPC 生效范围随之丢失、内网解析中断；改动前用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览删除/替换范围。

### 替代迁移流程：先建新→切换→再下线

1. 栈内新逻辑 ID 建新规则（新 `RuleName` 与目标配置），与旧规则并存，显式 `DeletionPolicy: Retain`。
2. 切换生效范围：新旧 `ZoneName` 不同可先关联新规则再解绑旧规则，靠最长匹配平滑切换；`ZoneName` 相同受同 VPC 唯一限制，须先解绑旧再关联新，有短暂窗口，安排在变更窗口执行。
3. 验证 VPC 内解析已命中新规则。
4. 下线旧规则：按上文删除边界解绑后删除；旧规则若在其他栈，先改 `DeletionPolicy: Retain` 移出栈，再经控制台/API 删除。
