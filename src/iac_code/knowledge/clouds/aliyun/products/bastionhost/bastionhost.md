# 堡垒机（BastionHost）

阿里云堡垒机（BastionHost）为服务器、数据库等资产提供统一的运维访问入口、访问授权与操作审计：运维人员经堡垒机访问后端资产，可纳管的资产数量与并发上限由实例规格决定，审计数据的存储容量与运维带宽可在默认配置上扩展。在 ROS 中，`ALIYUN::BastionHost::Instance` 用于购买堡垒机实例，`ALIYUN::BastionHost::Host` 用于把主机纳入实例纳管，典型顺序是先创建实例、再纳管主机。本页支撑原生 ROS 模板编写与离线静态判断，不验证云端库存、权限、部署或运行时状态。

## 核心选型

- **版本与规格是两个维度**：`Version` 决定架构与运维能力（`Enterprise` 双引擎、支持数据库运维与密码自动轮转等高阶能力；`Basic` 单引擎、满足基础运维与审计），`Plan` 决定资产授权数与并发上限档位（50 至 10000 的固定整数档）。按可用性与运维能力要求选版本、按纳管资产规模与并发运维量选规格，两者不得互相替代。版本能力对比、规格档位、容量扩展、网络接入与订阅决策见[购买与配置堡垒机实例](knowledge://clouds/aliyun/products/bastionhost/instance-provisioning.md)。
- **容量按需加购**：默认存储不足时加购 `ExtendedStoragePlans`（TB），默认带宽不足时加购 `ExtraBandwidth`（Mbps）；两者必填，不加购也显式写 0。
- **主机来源与端点类型决定纳管配置**：`Source` 区分 ECS 实例、本地主机、RDS 专属集群主机，`ActiveAddressType` 决定使用内网还是公网端点，并决定哪个地址字段必填。来源选择、实例依赖与地址配置见[将主机纳入堡垒机纳管](knowledge://clouds/aliyun/products/bastionhost/host-onboarding.md)。

## 资源依赖与复用决策

依赖方向为 Host → Instance：`Host.Properties.InstanceId` 填**堡垒机实例 ID**，不是 ECS 实例 ID，也不是被纳管的资产实例 ID。

- **同栈创建**：先声明 `Instance`，在 `Host` 中用 `Fn::GetAtt` 引用其 `InstanceId` 输出；引用即建立隐式依赖，保证实例先于主机创建，无需额外 `DependsOn`，仅当顺序无法用引用表达时才用 `DependsOn`。具体写法见主机专题。
- **复用已有实例**：由参数传入实例 ID，不再创建 `Instance` 资源；实例 ID 可调用 `DescribeInstances` 查询。

标识类输出为 `Instance` → `InstanceId`、`Host` → `HostId`，均经 `Fn::GetAtt` 获取，可写入 `Outputs`。`Instance` 的 `Ref` 返回值未在离线官方 schema 摘要中确认，未经核实不要用 `Ref` 替代取实例 ID 的写法。

## 关键约束

- 必填属性即使取 0 或等于服务默认值也必须显式写入；用户明确指定的取值同样显式写入。可选属性仅在用户要求或满足启用条件时填写，不主动补默认值（如 `PeriodUnit` 默认 `Month` 只是产品知识，不构成自动写入的理由）。
- 枚举值大小写敏感（如 `Ecs` 而非 `ECS`）；`Plan`、`ExtendedStoragePlans`、`ExtraBandwidth`、`Period` 为 integer，不得写成字符串；遵守各字段范围与长度限制。
- 条件必填字段按触发条件补齐：主机地址字段随 `ActiveAddressType` 取值必填（对应关系见主机专题）；导入类字段（`SourceInstanceId`、`InstanceRegionId`）的必填条件存在证据不一致，落配置前以官方 schema 核实（见主机专题）。
- 参数化：数值规格可用 Number 参数，`StartInstanceParam` 等 map 属性可用 Json 参数；敏感输入设 `NoEcho: true` 避免回显；用户指定的参数类型优先，通用参数规则见模板参数规范页。
- 未列出的字段、被截断的注记或版本差异，使用前查官方 schema（ROS `GetResourceType`）或帮助文档，不得凭字段名或 API/SDK 参数推断 ROS 层级、臆造取值或产品能力；无法确认时向用户说明。

## schema 查询与临时故障重试

查询工具（`GetResourceType`、文档搜索）临时不可用或 DNS 解析失败时，短暂等待后对同一调用重试一次；仍失败则报告临时故障，基于已核实的离线资料编写并明确标注未确认项。不得据查询失败认定资源类型或接口不受支持，也不得臆造 schema 内容。静态校验仅证明模板结构、依赖与引用正确，不代表云端部署结果。

## 导航

- 产品知识总目录：[knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 原生模板最佳实践（条件部署、资源引用、常用函数、Outputs）：[knowledge://clouds/aliyun/products/ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（Parameters、AssociationProperty、Label、分组等通用规则）：[knowledge://clouds/aliyun/products/ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- 官方资源文档：[ALIYUN::BastionHost::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bastionhost-instance)、[ALIYUN::BastionHost::Host](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bastionhost-host#concept-b0f2903)

模板级通用规则（`Ref` / `Fn::GetAtt` 合法目标、命名保留、Conditions、交付校验等）以上述 ROS 页面为准，本页不重复。修改既有模板时，本页约束仅适用于 BastionHost 资源，不据此删除或改写其他既有资源；模板中的环境开关、条件命名属于模板设计，不是产品全局限制。
