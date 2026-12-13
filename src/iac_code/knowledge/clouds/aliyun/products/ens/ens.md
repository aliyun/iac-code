# 边缘节点服务 ENS

边缘节点服务 ENS（Edge Node Service）基于运营商边缘节点和网络构建，一站式提供靠近终端用户、全域覆盖的弹性分布式算力、网络与存储资源，通过终端数据就近计算和处理，优化响应时延、中心负荷与整体成本，适合把业务下沉到运营商侧边缘的场景，而不是替代中心地域的通用算力（[什么是边缘节点服务 ENS](https://help.aliyun.com/zh/ens/product-overview/what-is-ens)、[ENS 产品文档](https://help.aliyun.com/zh/ens/)）。

ROS 侧本页覆盖两类资源，字段定义不同，输入与输出不能互换使用：

- `ALIYUN::ENS::Instance`：在指定 ENS 区域新建预付费边缘实例（[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-instance#concept-1917821)）；计费、容量、登录与网络配置见[新建 ENS 实例](knowledge://clouds/aliyun/products/ens/create-instance.md)。
- `DATASOURCE::ENS::Instance`：按实例 ID 只读查询一个已存在的实例，不创建资源（[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-ens-instance)）；复用与同栈回读见[查询与复用已有 ENS 实例](knowledge://clouds/aliyun/products/ens/query-existing-instance.md)。

## 核心选型：新建还是复用

- 需要新增边缘算力、实例由本栈创建和回收：用 `ALIYUN::ENS::Instance`，创建前须确定区域、镜像、规格、系统盘/数据盘容量、购买时长与数量；约束与取舍见[新建 ENS 实例](knowledge://clouds/aliyun/products/ens/create-instance.md)。
- 实例已在栈外存在（其他栈、控制台或既有业务创建），只需读取其镜像、网络或磁盘信息供其他资源或 `Outputs` 引用：用 `DATASOURCE::ENS::Instance`，不要在栈内重复创建；接法见[查询与复用已有 ENS 实例](knowledge://clouds/aliyun/products/ens/query-existing-instance.md)。
- 同栈先建后查：数据源的 `InstanceId` 取实例资源的 `InstanceId` 输出，依赖由引用自动建立；只有需要数据源独有输出时才追加数据源，否则直接引用实例资源输出，少一层资源。
- 字段要不要在线核对：离线官方摘要已覆盖的必填属性、取值约束与输出清单可直接使用；未覆盖、截断或冲突的部分按[字段核实与查询入口](knowledge://clouds/aliyun/products/ens/field-verification.md)处理。

## 会改变设计的关键约束

- 计费模型：`PaymentType` 仅支持 `Subscription`，`Period` 必填且须显式写入；此资源只能按预付费设计，不能按量付费，时长与续费取值见新建专题。
- 位置与规格：区域字段是 `EnsRegionId`，不是中心地域的 `RegionId`；`InstanceType` 与 `ImageId` 必须在目标 ENS 区域可用，不能套用中心云 ECS 的取值，可用组合不在离线摘要内。
- 磁盘：`DataDiskSize` 与 `SystemDiskSize` 是两个独立必填字段，不能互相替代；`DataDiskSize` 的官方摘要文案与字段名不一致，容量语义须先核实再配置，见新建专题。
- 必填显式：创建实例的 7 个必填属性必须显式写入 `Properties`，取值等于服务默认值也不能省略；清单与逐项约束见新建专题。
- 输出边界：两类资源的 `Fn::GetAtt` 输出集不同，只能取目标资源自身输出清单内的属性，不能按另一类型或 API/SDK 返回字段推断；`Password` 不可回读。清单与差异见两个资源专题。
- 网络：实例可通过 `VSwitchId` 接入已有交换机；离线摘要未收录 ENS 网络侧资源类型，需要同栈声明网络资源时先查官方 ROS 资源目录。

边缘节点库存、规格与镜像可用性、账号权限和运行时健康无法离线确认，部署前以官方文档与控制台核实。通用 ROS 模板语法（`Ref`/`Fn::GetAtt` 的合法目标、`Conditions`、参数元数据等）以 ROS 官方模板语法文档为准，本页与专题只记录 ENS 特有部分。
