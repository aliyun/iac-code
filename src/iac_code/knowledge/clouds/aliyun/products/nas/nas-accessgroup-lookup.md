# 查询既有 NAS 权限组信息

本页覆盖 `DATASOURCE::NAS::AccessGroup` 在复用场景下的适用条件、查询输入、刷新决策与输出引用，返回[文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md)。权限组与授权规则的创建约束见[配置 NAS 客户端访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。

## 何时采用

- 权限组已存在、生命周期不由 ROS 接管，而挂载点换绑核对、授权审计或栈输出需要其类型、描述、规则数量或挂载点使用数量时，声明 `DATASOURCE::NAS::AccessGroup`，按传入的权限组名称查询单个既有权限组。查询只读取信息，不创建、不修改、不删除权限组，删除资源栈也不会删除被查询对象。
- 只需把既有组名传给 `ALIYUN::NAS::MountTarget` 或 `ALIYUN::NAS::AccessRule` 时，经无默认值 String 参数传入即可，不必声明查询；参数只提供名称，不提供组类型、规则数量等属性。
- 需要新建授权容器、修改规则或由 ROS 接管生命周期时，使用 `ALIYUN::NAS::AccessGroup` 与 `ALIYUN::NAS::AccessRule`，并回到[配置 NAS 客户端访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)决策。
- 同栈新建 `ALIYUN::NAS::AccessGroup` 时，下游资源直接用 `Fn::GetAtt` 取其返回的 `AccessGroupName`；本数据源面向既有权限组，类型与使用情况不能从创建资源的返回值取得。

## 输入与刷新决策

- `AccessGroupName`：String，必填，允许更新，指向要查询的既有权限组名称，通常经无默认值 String 参数由调用方传入。资源栈更新时改传名称即改查另一个权限组，不是重命名当前权限组；下游引用、条件与输出预期需随之重新核对。离线只能核对引用表达式，不能验证该名称在云端是否存在（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroup)）。
- `RefreshOptions`：String，可选，允许更新，有效值仅 `Never` 与 `Always`，决定资源栈更新时数据源的刷新策略：
  - `Never`（默认，省略即此值）：更新资源栈时不刷新数据源，沿用已读取属性；权限组的规则或挂载点绑定在栈外变化后，栈内引用值不会随之变化。
  - `Always`：更新资源栈时始终重新查询。挂载点换绑核对、授权审计或栈输出需要反映当前规则数量、挂载点使用数量或类型，而相关对象可能在栈外被修改时，显式选择 `Always`。
- 刷新策略只决定资源栈更新时是否重查，不修改权限组或规则；把 `Never` 理解为“自动同步栈外变更”是常见误解。

## 返回属性与引用

可引用输出为 `RuleCount`、`AccessGroupType`、`Description`、`AccessGroupName`、`MountTargetCount`，一律用 `Fn::GetAtt` 读取，形如 `{"Fn::GetAtt": ["<数据源逻辑ID>", "<属性名>"]}`，栈输出使用同一表达式。完整定义与 JSON/YAML 示例见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroup)。按业务用途理解：

- `RuleCount`：该权限组包含的权限规则数量，用于授权基线、审计以及评估调整规则的影响面。
- `AccessGroupType`：权限组类型，用于换绑前与挂载点网络类型核对；它本身不保证客户端已获授权。
- `Description`：权限组描述信息，用于识别查询对象和审计留档。
- `AccessGroupName`：回显被查询的权限组名称，可用于确认查询对象。
- `MountTargetCount`：应用该权限组的挂载点数量，用于评估规则变更或换绑影响面。

`RuleCount` 与 `MountTargetCount` 是数量，不是规则或挂载点明细列表。本页不推断组类型完整取值、权限组命名约束或具体计数值；创建约束见 [ALIYUN::NAS::AccessGroup schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup) 与[配置 NAS 客户端访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。

## 离线核对与操作边界

- `Properties.AccessGroupName` 的 `Ref` 指向已声明的 String 参数或能取得权限组名称的合法表达式，不写死环境相关名称；无默认值参数由调用方在部署时提供。
- 查询资源只声明 `AccessGroupName` 与 `RefreshOptions`，不得把创建侧 `AccessGroupType`、`FileSystemType` 或 `Description` 当作查询输入。
- `RefreshOptions` 若显式写入，只允许 `Never` 或 `Always`；省略即默认 `Never`，需要反映栈外规则或绑定变更时确认为 `Always`。
- 每个 `Fn::GetAtt` 的第一项是已声明的数据源逻辑 ID，第二项在上述五个官方返回属性内；拼写或大小写不符的属性名会在部署阶段才暴露。
- 数据源按条件启用时，引用其返回值的输出或下游资源应声明相同条件，避免条件不成立时引用未创建的数据源。
- 以上是离线结构与表达式核对；实际云端是否存在该权限组、返回数值是否与预期一致，只能在部署成功后检查，不在离线阶段宣称已验证。

## 易错边界

- 混淆“传名复用”与“查询信息”：只需依赖名称时传 String 参数；需要类型、描述或使用情况时才声明数据源。
- 混淆数据源与创建资源：`DATASOURCE::NAS::AccessGroup` 不能新建、重命名权限组，也不能修改规则或换绑挂载点；`ALIYUN::NAS::AccessGroup` 的可引用输出只有 `AccessGroupName`，类型与计数需经数据源读取。
- 以为更新资源栈会自动重查：默认 `Never` 不刷新，据旧 `RuleCount`、旧 `MountTargetCount` 或旧 `AccessGroupType` 做审计或换绑判断会出错。
- `Fn::GetAtt` 指向未声明的数据源逻辑 ID，或引用五个官方返回属性之外的属性名。
- 把 `RuleCount`、`MountTargetCount` 当作明细列表，或把查询成功等同于客户端已获授权；实际访问仍取决于挂载点绑定、规则内容、网络与挂载状态。

## 官方依据

- [DATASOURCE::NAS::AccessGroup](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroup)
- [ALIYUN::NAS::AccessGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup)
