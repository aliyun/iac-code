# Serverless 应用引擎（SAE）

SAE 是零代码改造、自适应弹性的应用全托管平台：从源代码、代码包或镜像部署应用与 Job 任务，代管计算、自动伸缩并内置日志、监控、负载均衡（[什么是 SAE](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)）。命名空间是逻辑隔离运行环境，每地域自带默认命名空间，隔离不足才新建自定义命名空间（[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)）。

## ROS 资源选择

只给资源短名时先映射到完整 ROS 类型名再写 `Type`。`ALIYUN::SAE::*` 由栈新建并管理生命周期；`DATASOURCE::SAE::*` 只读已存在对象，不创建、不导入、不接管，无删除保护。

- **镜像鉴权**：拉取镜像使用仓库用户名和密码时，选 `ALIYUN::SAE::Secret`，类型为 `kubernetes.io/dockerconfigjson`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-secret)）。仅 `SecretData` 可更新。[保密字典配置与排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md) · [凭据轮换与替换保护](knowledge://clouds/aliyun/products/sae/sae-secret-change-and-replacement.md)。用途或凭据不明时先查[镜像鉴权材料形态选型](knowledge://clouds/aliyun/products/sae/sae-secret-image-auth-material-selection.md)。
- **键值配置**：在已有命名空间使用 `ALIYUN::SAE::ConfigMap`，仅 `Data`、`Description` 可更新。[配置项专题](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md) · [配置项迁入与保护](knowledge://clouds/aliyun/products/sae/sae-configmap-import-and-protection.md)。
- **命名空间**：用 `ALIYUN::SAE::Namespace` [创建命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。名称和描述可更新，`NamespaceId` 不可更新，见[约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)。按[隔离层级](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)规划 VPC 和地域，按[隔离与成本](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-and-cost.md)安排开发测试应用启停。
- **接管既有命名空间**：先核实导入支持和标识符，再用 `DeletionPolicy: Retain` 保护旧资源。需换 ID 或无法导入时，先核对应用与网络影响，再规划替换。见[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。
- `ALIYUN::SAE::NlbBinding`：为已有 SAE 应用绑定 NLB，不创建应用或 NLB，应用与实例由栈外或同栈供值；官方所列字段均不允许更新，新建见[NLB 绑定约束](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-constraints.md)，存量纳管或替换见[NLB 迁入与替换保护](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-import-and-protection.md)。

其他 SAE 类型先查[官方 ROS 资源目录](https://help.aliyun.com/zh/ros/)与 `GetResourceType`，不凭字段名推断属性或约束。

## 查询命名空间

生成 ROS 模板前先加载 `iac-aliyun` 技能。

1. **选择查询方式**：已知单个目标用 `DATASOURCE::SAE::Namespace` [复用与查询](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。多目标用 `DATASOURCE::SAE::Namespaces` [批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)。下游只接受一个 ID 时先按[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)核实唯一性。
2. **刷新**：列表数据源唯一输入 `RefreshOptions` 为可选 String，允许更新。默认 `Never`，栈更新时沿用旧结果。需要最新结果时用 `Always` 并复核输出（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)）。
3. **匹配与归属**：收敛单目标按完整 `NamespaceId` 精确唯一命中；已限定地域/租户时交付前按权威期望逐项比对（[候选归属复核](knowledge://clouds/aliyun/products/sae/sae-namespace-candidate-ownership-check.md)），未限定则跳过强制比对。列表详情用 `RegionId`/`TenantId`，单项地域用 `BelongRegion`，不跨类型套用。
4. **放行或停止**：单目标须唯一命中且已限定维度一致；整份列表须逐项归属通过，未限定地域/租户可直接交付。零命中、多命中、归属不符、缺失/为空或详情项定位不到即停止绑定并复核，不取首项或整表冒充单目标。

列表顶层输出为 `NamespaceIds` 与 `Namespaces`。用 `Fn::GetAtt` 读取，`NamespaceId` 只在详情项内。必填参数不设 `Default`，`Required` 仅影响展示。参数化 `RefreshOptions` 时直接 `Ref` String 参数。参数校验按调用方明确要求配置（[参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。

## 参数与故障排查

- 参数名、绑定与输出见[参数绑定与输出核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)，参数关联和敏感值保护见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 已核实字段可直接使用。遇到字段缺失、版本差异或新冲突时查[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)。
- [发布单与应用占用](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md) · [运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md) · [导入操作细节](knowledge://clouds/aliyun/products/sae/sae-namespace-ros-import-procedure.md) · [换标识后旧目标排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)。
