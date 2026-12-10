# 弹性加速计算实例 EAIS

弹性加速计算实例 EAIS（Elastic Accelerated Computing Instances）是阿里云的 IaaS 级弹性计算服务，将 CPU 与 GPU 资源解耦：把 GPU 加速资源按需附加到已有 ECS 等客户端实例上，组合成所需的 GPU 规格，面向推理场景弹性使用，从而提高资源利用率、降低成本（[什么是 EAIS](https://help.aliyun.com/zh/eais/product-overview/what-is-eais)）。官方文档入口已标注「文档停止维护」（[EAIS 文档首页](https://help.aliyun.com/zh/eais/)），新建选型前先确认产品当前的售卖与支持状态；字段与约束以 ROS 官方资源定义为准。

## 核心选型：创建、查询还是绑定

- **新建实例 → `ALIYUN::EAIS::Instance`**。需要新的 GPU 加速资源时声明；依赖已有安全组与交换机，必填 `CreateWithNotebook`（Boolean）决定创建路径，`InstanceType` 为 EAIS 专用规格（不是 ECS 规格）；付费类型仅支持按量付费 `PayAsYouGo`。配置判断与输出见[创建 EAIS 实例](knowledge://clouds/aliyun/products/eais/create-eais-instance.md)；官方定义：[ALIYUN::EAIS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-instance)。
- **复用/查询已有实例 → `DATASOURCE::EAIS::Instance`**。按必填 `InstanceId` 只读查询单个实例，不创建、不修改资源；ID 指向堆栈外已有实例或同栈新建实例。刷新策略与条件查询写法见[复用与查询已有实例](knowledge://clouds/aliyun/products/eais/query-existing-eais-instance.md)；官方定义：[DATASOURCE::EAIS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-eais-instance)。
- **把 GPU 附加到客户端 → `ALIYUN::EAIS::ClientInstanceAttachment`**。将已有 EAIS 实例绑定到已有 ECS 或受支持的 ECI 客户端实例，只建立绑定关系，不创建实例；必填 `ClientInstanceId`、`InstanceId`（均为 String，不允许更新），EAIS 须处于可绑定状态。前提与数量限制见[绑定客户端实例](knowledge://clouds/aliyun/products/eais/attach-eais-to-client.md)；官方定义：[ALIYUN::EAIS::ClientInstanceAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-clientinstanceattachment)。

## 关键约束与操作判断

- 复用优先：实例已存在、只需读取信息或绑定时，用数据源查询或绑定资源，不要重复声明创建资源；查询或绑定同栈新建实例时，用 `Fn::GetAtt` 引用创建资源的 `InstanceId` 输出，该引用同时表达资源间依赖。
- 网络资源不默认创建：`SecurityGroupId`、`VSwitchId` 由调用方参数提供，或引用同模板声明的网络资源（如 `ALIYUN::ECS::SecurityGroup`、`ALIYUN::ECS::VSwitch`）。
- EAIS 规格与 ECS 规格是不同体系：不得套用 ECS `InstanceType` 取值或其参数关联；规格属库存相关参数，应参数化并在部署前确认目标地域可用性（见创建专题）。
- 三类资源的输出属性列表不同，不得互相套用；实例与数据源的 `Client*` 输出只反映关联客户端信息，不代表已配置绑定，建立绑定必须显式声明 `ALIYUN::EAIS::ClientInstanceAttachment`。`Status` 不在已核实输出列表内。
- 按环境开关控制创建、查询或绑定时，资源与引用它的输出使用同一条件，避免条件为假时输出引用未创建的资源；条件写法见[复用与查询已有实例](knowledge://clouds/aliyun/products/eais/query-existing-eais-instance.md)。
- 本页与专题未覆盖的字段（如 `InstanceType` 可取值、`EnvironmentVar` 列表项结构），查官方 Schema `GetResourceType`（`ResourceType` 传资源类型全名）或各专题链接的官方资源文档；专题已标注待核实项，不要凭推断补齐。字段是否存在、类型、必填性、枚举与可用输出以目标资源类型的 Schema 为准，语义与使用限制查官方文档；两者不一致时以 Schema 为准，不取两者并集。

## 相关导航

- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：ROS 条件部署、常用函数、常用资源与 Outputs。
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数规范、AssociationProperty 与参数分组。
- [index.md](knowledge://clouds/aliyun/products/index.md)：产品知识导航（产品归属不明时先查）。
- 上述页面不可读时，不要凭链接标题推测内容，退回本页与专题已核实的事实。
