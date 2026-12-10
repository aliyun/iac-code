# 边缘节点服务 ENS

边缘节点服务 ENS（Edge Node Service）基于运营商边缘节点和网络构建，一站式提供靠近终端用户、全域覆盖的弹性分布式计算、网络与存储资源，让终端数据就近计算和处理，优化响应时延、中心负荷与整体成本，适合把时延敏感业务下沉到运营商侧边缘（[什么是边缘节点服务 ENS](https://help.aliyun.com/zh/ens/product-overview/what-is-ens)、[ENS 产品文档](https://help.aliyun.com/zh/ens/)）。算力、网络与访问控制都可在 ROS 中声明式编排（[ENS 与 ROS 集成示例](https://help.aliyun.com/zh/ens/developer-reference/resource-orchestration-ros-integration-example)）。

本页是 ENS 相关原生 ROS 模板的产品入口，覆盖 `ALIYUN::ENS::Instance`、`DATASOURCE::ENS::Instance`、`ALIYUN::ENS::NetworkAclAssociation`，约束只适用于所列类型。通用 ROS 模板结构与内置函数见 `knowledge://clouds/aliyun/products/ros/ros-template.md` 与 [ROS 模板语法](https://help.aliyun.com/zh/ros/user-guide/template-syntax-1/)。

## 按要做的事选资源

- **新建边缘实例** → `ALIYUN::ENS::Instance`：在 `EnsRegionId` 指定的 ENS 节点（字段名不是 `RegionId`）用 `ImageId` 镜像与 `InstanceType` 规格创建实例，`Quantity` 控制数量，可用 `VSwitchId` 接入已有交换机。`EnsRegionId`、`ImageId`、`InstanceType`、`SystemDiskSize`、`DataDiskSize`、`Period`、`Quantity` 共 7 个属性必填；只支持预付费，`PaymentType` 仅 `Subscription`，必须同时规划 `Period`（单位月，1–9 或 12），按量付费需求不能用该类型满足。磁盘、计费、续费、登录与网络接入的配置判断见[创建 ENS 实例](knowledge://clouds/aliyun/products/ens/instance-creation.md)（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-instance#concept-1917821)）。
- **读取已有实例的配置** → `DATASOURCE::ENS::Instance`：按必填的 `Properties.InstanceId` 只读查询单个已存在实例，不创建也不修改资源，输出可供其他资源或 `Outputs` 引用。ID 来自参数（复用模板外实例）或同栈实例的 `Fn::GetAtt` `InstanceId`；`RefreshOptions` 默认 `Never`，栈更新时不刷新，要读最新配置须显式选 `Always`。输出清单与实例资源不同，批量查询改用 `DATASOURCE::ENS::Instances`。详见[查询已有 ENS 实例](knowledge://clouds/aliyun/products/ens/instance-query.md)（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ens-instance)）。
- **把网络 ACL 绑定到 ENS 网络** → `ALIYUN::ENS::NetworkAclAssociation`：把 `NetworkAclId` 指定的已有 ACL 关联到 `NetworkIds` 列出的一组已有 ENS 网络，只建立绑定，不创建 ACL、网络或实例，网络侧资源必须先存在。两属性均必填，`NetworkIds` 为 list、一次 1–30 个网络；官方属性表标注两属性均不允许更新，改绑定要按替换评估。唯一输出是 `NetworkAclId`。依赖与列表传参见[绑定网络 ACL 到 ENS 网络](knowledge://clouds/aliyun/products/ens/network-acl-binding.md)（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-networkaclassociation)）。

## 复用已有资源还是同栈创建

- **复用已有**：实例、ACL、网络的 ID 由参数或字面量传入，模板只声明查询或绑定资源；删栈只影响栈内的查询与绑定关系，不会删除被引用的本体。
- **同栈创建**：先声明本体再用引用传 ID，依赖由 `Ref` / `Fn::GetAtt` 自动建立。网络侧本体用 `ALIYUN::ENS::Network`、`ALIYUN::ENS::VSwitch`、`ALIYUN::ENS::NetworkAcl`，必填字段、网段与规则约束见[绑定网络 ACL 到 ENS 网络](knowledge://clouds/aliyun/products/ens/network-acl-binding.md)。常见接线：Network 的 `NetworkId` → VSwitch 的 `NetworkId`；VSwitch 的 `VSwitchId` → 实例的 `VSwitchId`；实例的 `InstanceId` → 数据源的 `InstanceId`；NetworkAcl 的 `NetworkAclId` 与 Network 的 `NetworkId`（放入数组）→ 绑定资源。
- **混合**：只把新建部分纳入栈，已有部分保持参数化；不要因为本页约束删除既有非目标资源。

## 会改变结论的边界

- 三类资源的 `Fn::GetAtt` 输出集互不相同，跨类型套用会失败，各自清单见对应专题。
- `ALIYUN::ENS::Instance` 与 `ALIYUN::ENS::NetworkAclAssociation` 的 `Ref` 返回值未被官方摘要覆盖，需要把返回值当作值使用时先查目标 schema，不得假定返回 `InstanceId` 或 `NetworkAclId`。
- 官方属性表中实例与绑定资源的多数属性「允许更新」为否，改配置不能预期原地更新；数据源的 `InstanceId`、`RefreshOptions` 允许更新。
- 字段未覆盖、描述截断或来源不一致时，用 [GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) 指定目标类型或专题链接的官方资源页核实；摘录只给出部分取值时按常见示例对待，不作校验白名单。
- 本页与专题只支撑模板编写与离线复核；节点、规格、镜像的可用性与库存、权限、可部署性、运行时健康需另行验证。
