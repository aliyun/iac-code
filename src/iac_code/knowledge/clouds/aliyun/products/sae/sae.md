# Serverless 应用引擎（SAE）

SAE 是零代码改造、自适应弹性的应用全托管平台：从源代码、代码包或镜像部署应用与 Job 任务，代管计算、自动伸缩并内置日志、监控、负载均衡（[什么是 SAE](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)）。命名空间是逻辑隔离运行环境，每地域自带默认命名空间，隔离不足才新建自定义命名空间（[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)）。

## 选型门与资源分流

只给资源短名时先映射到完整 ROS 类型名再写 `Type`。`ALIYUN::SAE::*` 由栈新建并管理生命周期；`DATASOURCE::SAE::*` 只读已存在对象，不创建、不导入、不接管，无删除保护。

- **Secret 选型门**：镜像应用需仓库凭据时，[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-secret) 的 `kubernetes.io/dockerconfigjson` 用于拉取镜像鉴权、材料为仓库用户名和密码，两项同时匹配才选用 `ALIYUN::SAE::Secret`；任一项不符或说不清即停止核实，不推断可存任意敏感数据或已加密。该类型由栈在已有命名空间内新建（须先存在），仅 `SecretData` 允许更新。必填项、`Data` 包裹与输出接线只读[保密字典配置与排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)，新建不预读其他 Secret 专题；轮换、改名、改类型、迁移或更新不生效才读[凭据轮换与替换保护](knowledge://clouds/aliyun/products/sae/sae-secret-change-and-replacement.md)；用途/材料存疑或超出已列范围才读[镜像鉴权材料形态选型](knowledge://clouds/aliyun/products/sae/sae-secret-image-auth-material-selection.md)。
- `ALIYUN::SAE::ConfigMap`：键值配置由栈在已有命名空间内新建维护，字段与输出见[配置项专题](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)。仅 `Data`、`Description` 可原地更新，`Name`、`NamespaceId` 变化须新建替换并保护旧配置；导入未核实前不得新建同名冒充接管，见[配置项迁入与保护](knowledge://clouds/aliyun/products/sae/sae-configmap-import-and-protection.md)。
- `ALIYUN::SAE::Namespace`：创建并管理命名空间，`NamespaceId` 不允许更新，创建约束见[创建命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。命名空间不是网络隔离边界，须分 VPC、跨地域规划，见[隔离层级](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)；成本治理不得牺牲已定隔离边界，见[隔离与成本](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-and-cost.md)。仅改 `NamespaceName` 或 `NamespaceDescription` 走栈更新，标识短段变化才走新建/替换，见[约束分流](knowledge://clouds/aliyun/products/sae/sae-namespace-name-id-constraints-and-change.md)。
- 既有命名空间要接管且不改 `NamespaceId`：先核实导入支持，可行则导入 `ALIYUN::SAE::Namespace` 并设 `DeletionPolicy: Retain`，不可行转新建替换，见[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)；已由栈管理而必须更换 `NamespaceId` 时走新建替换，先核对应用与网络影响并保护旧资源。不接管时按下节四步。
- `ALIYUN::SAE::NlbBinding`：为已有 SAE 应用绑定 NLB，不创建应用或 NLB，应用与实例由栈外或同栈供值；官方所列字段均不允许更新，新建见[NLB 绑定约束](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-constraints.md)，存量纳管或替换见[NLB 迁入与替换保护](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-import-and-protection.md)。

其他 SAE 类型先查[官方 ROS 资源目录](https://help.aliyun.com/zh/ros/)与 `GetResourceType`，不凭字段名推断属性或约束。

## 只读查询命名空间：按序四步，够用即停

**先判形态**。生成 ROS 模板前先加载 `iac-aliyun` 技能。只读查询且调用方已点名类型、参数绑定与输出时，本节已覆盖所需的资源枚举与输出，无需为同一结论重复检索。仅收敛、归属、转单项、迁入或报错才读专题。

1. **选查询方式**：已定位单目标且下游要单个标识或详情 → `DATASOURCE::SAE::Namespace`，**跳过盘点**（[复用与查询](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)）；多目标盘点或下游接收整份列表 → `DATASOURCE::SAE::Namespaces`，纯列表接线留在本节，盘点转迁入才读[批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)；下游只收单个标识但目标未定位 → 先列表再按第3步收敛（[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)）。
2. **定刷新**：列表数据源无必填属性，唯一输入 `RefreshOptions`（String、可选、允许更新），完整枚举仅 `Always`、`Never`；跨更新仍要最新结果才显式 `Always` 并**刷新后再放行**，默认 `Never` 更新不重查；只控更新时重查，不是查询开关或过滤器（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)）。
3. **匹配与归属**：收敛单目标按完整 `NamespaceId` 精确唯一命中；已限定地域/租户时交付前按权威期望逐项比对（[候选归属复核](knowledge://clouds/aliyun/products/sae/sae-namespace-candidate-ownership-check.md)），未限定则跳过强制比对。列表详情用 `RegionId`/`TenantId`，单项地域用 `BelongRegion`，不跨类型套用。
4. **放行或停止**：单目标须唯一命中且已限定维度一致；整份列表须逐项归属通过，未限定地域/租户可直接交付。零命中、多命中、归属不符、缺失/为空或详情项定位不到即停止绑定并复核，不取首项或整表冒充单目标。

**列表接线速查**：顶层输出仅 `NamespaceIds`（ID列表）与 `Namespaces`（详情列表），`NamespaceId` 等只是详情项字段；输出用 `Fn::GetAtt` 取顶层名，不用输入参数或资源本身替代。必填参数不设 `Default`，`Required` 只影响前端展示。调用方未要求时，不额外添加 `Required` 或 `Description`，也不把资源枚举自动写成 `AllowedValues`。参数类型与属性匹配，`RefreshOptions` 用 String、直接 `Ref`、不包 `Json`（[参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。

## 查阅顺序与纠偏

- 命中一条只读该专题，无报错不预读其他；已核实结论直接用。命名规则（含拼接与分隔符）按调用方约定执行。类型、必填项和校验落点要符合资源定义，参数关联和敏感信息保护按[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)处理。不为类型名、属性名、枚举、参数名、逻辑 ID 或措辞全库/跨产品检索。约定未定或落点存疑才读[参数绑定与输出核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
- 输入参数或引用报错：Secret 读保密字典专题，命名空间侧读该专题，逐个核对调用方绑定、参数命名与下游引用，不误用另一资源输入。类型或输出错误：先区分创建资源与只读数据源，再按专题核对各自返回属性；出处差异按已核实专题执行；字段未覆盖、截断、版本差异或新冲突才读[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)，仍不足标未确认。
- 发布单判读写[故障排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)；迁入前刷新复核读[运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)；执行导入读[导入操作细节](knowledge://clouds/aliyun/products/sae/sae-namespace-ros-import-procedure.md)；换标识后仍见旧目标读[换标识后旧目标排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)。
