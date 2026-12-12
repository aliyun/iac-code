# ASM 实例规格与版本的选型条件

主入口：[阿里云服务网格 ASM](knowledge://clouds/aliyun/products/asm/asm.md)。

何时读本页：在 ROS 模板中创建 `ALIYUN::ASM::ServiceMesh`，需要按业务 Pod 规模与是否生产环境决定实例档位，或需要确认 `ClusterSpec`、`Edition`、`IstioVersion` 的取值来源时。

## 三档适用条件对照

依据[官方产品概述](https://help.aliyun.com/zh/asm/product-overview/what-is-asm)的「版本介绍」：ASM 按功能及支撑能力划分为标准版、企业版和旗舰版；商业版在标准版基础上增强多协议支持与动态扩展能力，提供精细化服务治理、完善零信任安全体系，并提升性能与大规模集群支持能力，适用于多语言互通、精细治理与生产环境大规模使用服务网格的场景。

| 档位 | `ClusterSpec` 取值 | 适用场景 | Pod 数规模 | 关键说明 |
| --- | --- | --- | --- | --- |
| 标准版（免费版） | `standard` | 功能测试体验 | 50 以内 | 无企业级增强能力，官方不推荐用于生产环境 |
| 企业版（商业版） | `enterprise` | 中小规模生产 | 1000 以内 | 具备企业级增强能力，有 SLA 保障 |
| 旗舰版（商业版） | `ultimate` | 大规模生产 | 10000 以内 | 面向大规模生产；增强能力与保障条款以官方概述为准 |

未确认项：所供概述摘录中旗舰版一行的增强能力/SLA 描述不完整，旗舰版是否含 SLA 等细节以官方产品概述页面为准，不推断。

## 选型决策

1. 估算将纳入网格管理的业务 Pod 总数（数据面代理规模），并明确是测试体验还是生产环境。
2. 仅做功能测试/体验且 Pod 数不超过 50：选 `standard`；不要为节省成本把标准版用于生产——官方明确不推荐，且无企业级增强能力。50 Pod 是标准版的支撑规模上限，对测试环境同样生效：测试但 Pod 数超过 50 时也不能选 `standard`，按下一步选商业版档位。
3. 生产环境（或超出标准版规模的测试场景）、Pod 数不超过 1000：选 `enterprise`，获得企业级增强能力与 SLA 保障。
4. Pod 数超过 1000 且不超过 10000（生产，或超出企业版规模的测试场景）：选 `ultimate`；各档 Pod 规模上限均为支撑能力约束，与环境无关。
5. Pod 数超过 10000 或需要更高保障：超出官方给出的规模上限，不推断扩容方式，向官方产品资料或商务渠道确认，不在模板中臆造规格。

接近上限时建议直接选更高档位，避免上线后触及规模约束。Pod 规模是产品支撑能力描述，ROS 资源定义中没有按 Pod 数量的校验条件；规模评估须在选型阶段完成，不能指望模板校验兜底。

## 模板落实与取值确认

- `ClusterSpec`（string，可选）：官方 AllowedValues 为 `standard`、`enterprise`、`ultimate`，[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-asm-servicemesh)描述与档位一一对应（standard 标准版、enterprise 企业版、ultimate 旗舰版）。明确选定档位后应显式写入该属性；官方 schema 摘要未给出其默认值，不要依赖服务端默认档位。最短局部片段：`"ClusterSpec": "enterprise"`。
- `Edition`（string，可选）：官方仅描述为实例版本，未给出取值，其与 `ClusterSpec` 的关系也未确认；使用前查询 ROS `GetResourceType` 的 `ALIYUN::ASM::ServiceMesh` schema 或官方资源页，不臆造取值，不假设它与 `ClusterSpec` 可互换或取值相同，也不要用产品版本中文名或 `ClusterSpec` 取值反推其枚举。
- `IstioVersion`（string，可选）：可用版本以官方定义为准。规格档位与 Istio 版本是两个维度，不要混同；选版本时注意功能门槛，例如 `CRAggregationEnabled` 要求 ASM 实例版本不低于 v1.9.7.93，低版本实例不要开启。
- 取值来源与查询失败时的处理：三个字段都以 ROS `GetResourceType` 返回的 `ALIYUN::ASM::ServiceMesh` schema 为准，[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-asm-servicemesh)作对照；查找顺序与检索/元数据接口失败时的降级判断见主入口[阿里云服务网格 ASM](knowledge://clouds/aliyun/products/asm/asm.md)的「按需读取与资料查找顺序」。未取得定义的字段标为未确认项，不据此断言字段不存在，也不臆造取值。
- 未确认项汇总：旗舰版增强能力/SLA 细节（摘录不完整）、`Edition` 取值、`ClusterSpec` 默认值、`IstioVersion` 可用版本列表。

## 易错边界

- 标准版的 50 Pod 上限是支撑规模描述，超过后不能假定服务仍按预期支撑；企业版、旗舰版同理。
- 三档对照来自产品概述，属于选型依据而非 ROS 校验规则；实际创建结果与计费以云端为准。

## 官方资料

- 产品概述（版本介绍与档位规模）：https://help.aliyun.com/zh/asm/product-overview/what-is-asm
- ROS 资源定义（`ClusterSpec` 枚举、`Edition`/`IstioVersion` 字段）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-asm-servicemesh
