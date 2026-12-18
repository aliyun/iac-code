# 迁移栈外角色进栈与既有角色保护

产品入口见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)「核心选型」。本页只处理控制台等栈外途径创建的既有 `ALIYUN::ResourceManager::Role` 迁入栈管理的决策与保护顺序；栈内新建的属性、参数与输出见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)，授权就绪核对见[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)，已部署栈改属性的原地生效与替换判断见[更新资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/update-role.md)。

## 何时采用：先分复用与纳管

企业要把控制台或其他栈外途径创建的角色改由 ROS 栈管理时，先按真实诉求分流，两条路径不混用：

- **只引用既有角色**：下游只需要使用该角色，不需要栈管理其生命周期。不声明 `ALIYUN::ResourceManager::Role` 资源，由调用方经专用输入参数传入已核实的 `RoleId` 或 `Arn`（两者不可互替，需要哪种与调用方确认）；条件分支下的标识处置见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「下游引用处置：角色」，复用角色的授权核对见[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)。误把「想用既有角色」当成「要纳管」，会无谓新建第二个角色，或落入下文同名未核实分支。
- **确需栈管生命周期**：需要由栈统一创建、更新和处置角色配置，才进入纳管迁移分支；未完成下文核实与保护顺序前不改模板，也不删除既有角色。

## 官方边界与同名声明核实

- 官方资源定义给出创建语义：`RoleName`、`AssumeRolePolicyDocument` 必填，`Description`、`MaxSessionDuration` 可选（3600–43200 秒）；允许更新的是 `AssumeRolePolicyDocument`、`MaxSessionDuration`，不允许更新的是 `RoleName`、`Description`；返回 `RoleId`、`Arn` 等属性。摘录未提供把栈外既有角色导入或纳管为栈资源的机制，也没有可传入既有 `RoleId` 的导入属性。
- 同名声明行为未核实：栈外已存在同名角色时，模板声明同名 `RoleName` 的结果是接管、冲突还是创建失败，摘录未说明。改模板前先查[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)是否补充纳管或导入语义，或用 ROS `GetResourceType` 查询该类型能力；均无结论时标注「未核实，需查询官方 schema」，保持引用既有角色或维持栈外管理，不因同名推断接管成功。
- 删旧腾名高风险：先删除既有角色腾出名称再建同名新角色，会立即中断依赖旧 `RoleId`、`Arn` 的授权与下游扮演；新角色是新建实例，按返回清单返回自身的 `RoleId`、`Arn`，旧标识固化的引用不会自动跟随。删除后的失效与恢复行为摘录未覆盖，未经核实不得采用。

## 保护性迁移顺序

确认迁入栈管理而同名接管未获证实时，按新建与切换保护既有角色，顺序不可颠倒，不臆造纳管或删除属性：

1. **盘点并锁定旧角色**：记录旧角色 `RoleId`、`Arn`、扮演策略与授权来源；盘点所有下游引用（本模板 Outputs 与其他资源、其他栈、授权策略及外部系统固化的旧标识），迁移窗口内冻结旧角色变更。
2. **按四属性新建角色**：用 `ALIYUN::ResourceManager::Role` 声明新角色，属性仅 `RoleName`、`AssumeRolePolicyDocument`、`Description`、`MaxSessionDuration`，取值与既有角色逐项核对（`MaxSessionDuration` 为 3600–43200 秒），声明写法、参数与输出见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)。`RoleName` 在旧角色退役前避开既有名称，不依赖未核实的同名接管行为；确需沿用同名，仍先完成同名核实。
3. **授权就绪另核**：新角色创建成功只证明角色存在且扮演策略已写入，不证明下游操作权限；按[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)逐项核对受信主体、操作、范围、授权来源与核实状态，缺项标「未核实」，不因角色新建推定授权等价；缺口未闭合前不切换下游引用。
4. **逐项切换下游引用并验证**：把确需栈管的下游引用逐项从旧 `RoleId`、`Arn` 改为新角色输出，覆盖模板 Outputs、其他资源属性、其他栈、授权策略及固化旧标识的外部系统；每项切换后验证预期主体可扮演且目标操作可用，不用一句「已切换」代替逐项结论。`Arn` 与 `RoleId` 不可互替，按下游所需选择；条件分支中的引用处置见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)。
5. **旧角色退役交栈外治理**：全部引用切换并验证通过后，重扫确认无残留依赖，再按企业既有栈外治理流程退役旧角色；摘录未提供角色删除或纳管属性，不在模板中臆造 `Import` 或删除类字段。退役后旧 `RoleId`、`Arn` 是否可复用未核实，不据此规划新角色命名。

## 与其他专题的分工

已部署栈改 `AssumeRolePolicyDocument`、`MaxSessionDuration` 是否原地生效，改 `RoleName`、`Description` 的替换或拒绝判断归[更新资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/update-role.md)，本页不重复展开；迁移完成后的后续属性更新仍按该专题核对。授权证据边界与逐项清单见[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)；新建角色的属性、参数与输出见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)。

依据：[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)（创建语义、四属性更新标记与返回值）。纳管、导入、删除与同名冲突行为摘录未覆盖，均按未核实处理；查询入口为该定义、ROS `GetResourceType` 与[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)。
