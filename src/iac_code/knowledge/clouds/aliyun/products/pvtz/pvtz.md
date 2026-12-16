# 云解析 PrivateZone（PVTZ）

云解析 PrivateZone 提供阿里云 VPC 内的内网域名解析。其转发管理能力把 VPC 内命中指定域名的 DNS 请求，经出站终端节点转发到外部 DNS 系统（如 IDC 自建 DNS、第三方解析服务），配合入站终端节点实现混合云场景下云上与云下 DNS 解析互通。本页覆盖 ROS 原生模板中的两类资源：创建解析转发规则（`ALIYUN::PVTZ::Rule`）与查询既有转发规则（`DATASOURCE::PVTZ::Rule`）。其他 PVTZ 资源（Zone 本体、VPC 关联、解析端点等）本页未覆盖，涉及时先查官方资源目录或 ROS `GetResourceType` 核实类型与字段。

## 核心选型

- **新建还是复用**：规则尚不存在、转发配置要随资源栈创建和更新维护时，用 `ALIYUN::PVTZ::Rule` 创建，见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)；规则已存在、只需读取属性供输出或其他资源引用时，用 `DATASOURCE::PVTZ::Rule` 查询，见[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)。数据源只读，不能补齐不存在的规则。
- **端点复用与同栈创建**：转发规则依赖已存在的出站终端节点，优先复用既有端点；以参数传入既有端点 ID 时，其存在性由调用方保证，模板无法校验。同栈创建前置资源时，经 `Ref`/`Fn::GetAtt` 引用会由 ROS 自动推导创建顺序；无直接引用关系的先后顺序用 `DependsOn` 显式声明。
- **条件化查询**：按环境或开关决定是否执行查询时，条件用法见[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)。
- **更新栈时要不要重查**：`DATASOURCE::PVTZ::Rule` 的 `RefreshOptions` 可选，省略时默认 `Never`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)），更新资源栈时不会重新查询，输出沿用旧值；旧输出不代表规则现状，不能据此让下游继续按旧值配置。下游要读取栈外变更后的最新 `ForwardIp`、`Vpcs` 等属性时，显式设为 `Always`。刷新只重新查询，不修改规则；刷新判定见[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)。

## 关键约束

- `Type` 唯一合法取值为 `OUTBOUND`（将 DNS 流量转发至一个或多个外部 IP 地址），即使经参数传入也须满足该枚举。
- `EndpointId`、`ForwardIp`、`RuleName`、`Type`、`ZoneName` 五个输入属性均必填，创建时全部显式写入。`ZoneName`、`Type`、`EndpointId` 创建后不允许修改，变更与删除决策见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。
- `ForwardIp` 是必填输入的对象列表，不是字符串；`Vpcs` 只是输出属性，不得当作 VPC 绑定的可写输入。目标 IP 限制与列表结构见创建专题。
- 两类资源的 `Fn::GetAtt` 输出属性相同：`CreateTime`、`EndpointId`、`EndpointName`、`ForwardIp`、`RuleName`、`Type`、`Vpcs`、`ZoneName`。列表不含 `RuleId`；`RuleId` 只是数据源的必填输入，与输出不得混淆。
- 规则创建后须通过“生效范围设置”关联 VPC 才在该 VPC 内生效；出站终端节点必须与关联 VPC 同地域，否则转发规则无法正常解析。

## 相关页面

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、常用函数、`DependsOn`。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数必填性、AssociationProperty、分组。
- [产品索引](knowledge://clouds/aliyun/products/index.md)。

## 官方资料

- [ALIYUN::PVTZ::Rule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)
- [DATASOURCE::PVTZ::Rule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)
- [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)
