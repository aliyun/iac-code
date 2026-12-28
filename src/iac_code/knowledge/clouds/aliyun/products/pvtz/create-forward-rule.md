# 创建解析转发规则（ALIYUN::PVTZ::Rule）

## 何时采用

用 `ALIYUN::PVTZ::Rule` 将 VPC 内指定域名的 DNS 查询转发至外部 DNS，并由资源栈维护配置。出站终端节点和 VPC 生效范围须另行配置。只读现有规则见[查询与复用](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)，按环境切换见[条件部署](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)。

## 依赖与创建顺序

1. **出站终端节点先就绪**：`EndpointId` 指向已有出站终端节点。按[产品指南](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)，创建端点需指定：出站 VPC（所有出站 DNS 查询流量经此 VPC 转发）；安全组（出方向 53 端口须放行，入向规则不影响转发，仅支持非托管安全组）；出站流量源 IP（可用区子网内未被占用的 IP，至少 2 个、建议分布在不同可用区，最多 6 个；不填则系统自动分配）。端点对应的 ROS 资源类型未在本页核实，先查官方资源目录或 `GetResourceType`。
2. **创建转发规则**：显式填写 `EndpointId`、`ForwardIp`、`RuleName`、`Type`、`ZoneName`。同栈依赖见[引用与排序](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。
3. **设置生效范围**：规则须绑定 VPC 才生效，支持关联同账号和跨账号 VPC。生效范围也可选择已部署解析器的自建 DNS 集群，此时产品指南说明无需配置出站终端节点；但 ROS 资源目录摘要中 `EndpointId` 为必填，本页覆盖 VPC 内网生效模式，自建集群模式的编排支持先查官方资源定义或 `GetResourceType`。资源摘要未列出 VPC 绑定输入属性（`Vpcs` 只是输出），生效范围对应的编排资源或 API 须另行核实。

## 配置判断

- `ForwardIp`：转发目标列表，每项为对象，包含必填的 `Ip`（String）与 `Port`（Integer）。常见示例（完整定义见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)）：

  ```json
  "ForwardIp": [{"Ip": "192.0.2.53", "Port": 53}]
  ```

  [产品指南](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)对目标的限制：最多 6 个，支持私网与公网 IP；`100.100.2.136~100.100.2.138`、`100.100.2.116~100.100.2.118` 为系统预留地址，不可配置为目标；目标为公网 IP 时，需为出站 VPC 开通 NAT 网关并配置 SNAT（见 [UpdateResolverRule](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-updateresolverrule)）；出站 VPC 与入站 VPC 为同一 VPC 时，转发规则中的外部 DNS IP 不能与入站终端节点服务 IP 相同。违反目标限制会导致创建失败。经 Json 参数整体传入时保持对象列表结构，不要压成字符串；`ForwardIp`、`Vpcs` 的层级结构以官方 schema 为准，不凭字段名或 API/SDK 参数推断 ROS 层级。
- `ZoneName`：需要转发的域名。支持根域（输入 `.`）、顶级域（如 `com`、`cn`、`top`）与完整域名；解析请求同时命中多个转发域名时，最长域名匹配优先生效。不同规则关联同一 VPC 时，转发域名不允许相同；与内网域名解析设置相同生效范围时，转发域名可以相同，但关联 VPC 内的解析请求由内网域名解析优先处理。
- `RuleName`：按业务含义命名。
- **外部输入经参数传入**：五个必填属性逐项 `Ref` 对应参数；参数类型与必填性表达见[输入与输出约束](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。取值限制用参数的 `AllowedValues` 表达（如 `Type` 仅 `OUTBOUND`）。
- **新建规则**：`RuleId`、`RefreshOptions` 仅用于数据源，见[输入与输出约束](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。新建不会接管原规则，见[分支切换](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)。

## 变更与删除

- [产品指南](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)明确：转发规则一旦创建，不允许修改规则类型、转发域名、出站终端节点；[ROS 资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)的“允许更新”列对 `ZoneName`、`Type`、`EndpointId` 亦为否。需要调整时先添加一条新规则再删除旧规则，评估变更影响时按资源替换对待；`ForwardIp`、`RuleName` 允许更新。
- 删除规则前，须先取消该规则绑定的 VPC 关联，再删除转发规则。
- 输出属性列表见[输入与输出约束](knowledge://clouds/aliyun/products/pvtz/pvtz.md)，不含 `RuleId`。需要把新建规则的 ID 交给数据源或其他资源时，创建资源的 `Ref` 返回值未在已核实来源中列出，先经官方文档或 `GetResourceType` 确认后再写引用。`Vpcs` 子字段结构未核实，引用前查官方 schema（见“配置判断”）。

## 转发异常的排查顺序

先按[查询与刷新](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)排除查错对象和结果过期，再依次检查以下配置，定位原因后停止排查。

1. **生效范围**：先核对生效范围是否包含目标 VPC（绑定要求见「依赖与创建顺序」第 3 步；可结合查询输出 `Vpcs` 核对，子字段以官方 schema 为准）；未绑定时规则存在但不转发，修复动作是补设生效范围。
2. **端点与转发配置**：出站终端节点与关联 VPC 须同地域（见[输入与输出约束](knowledge://clouds/aliyun/products/pvtz/pvtz.md)）；端点安全组与出站源 IP 按“依赖与创建顺序”核对；`ForwardIp` 按“配置判断”核对目标限制、系统预留段与公网 SNAT 要求。
3. **域名匹配与优先级**：按“配置判断”的 `ZoneName` 规则核对最长域名匹配、同 VPC 内转发域名是否重复，以及同生效范围下内网域名解析优先应答；被内网解析优先应答时，转发规则不会接管该域名在关联 VPC 内的解析。

确认转发目标错误后更新 `ForwardIp`，规则名错误时更新 `RuleName`。修改不可更新属性时按替换处理。
