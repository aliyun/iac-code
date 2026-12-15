# 按条件启用角色与资源组查询

产品入口见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)「关键约束与排查」。

## 何时采用

同一模板服务多环境，调用方用 `String` 环境参数（可用 `AllowedValues` 限定）决定是否创建角色或执行资源组查询；条件不成立的资源不创建、不执行。调用方未要求条件时不声明 `Conditions`，无需按本页排查。

## 条件链与语义核对

逐环节核对，任一不一致可致条件永不成立或启用环境颠倒：

1. 调用方实际取值 → `Fn::Equals` 的比较字面量（`Ref` 环境参数）→ 字面量须在参数 `AllowedValues` 中，拼写、大小写一致。
2. 资源所挂 `Condition` 名与 `Conditions` 声明逐字一致，不另造同语义条件；调用方要求保留的条件与参数不因排查删除。
3. 名称一致仍须核语义：字面量须对应调用方要求新建角色的环境，挂成另一个合法条件会颠倒启用环境；资源与输出各挂不同条件时，先按启用语义判定哪方挂错并修正，再确认该环境跳过是否预期。

最短常见示例：

```json
"Conditions": {"IsProduction": {"Fn::Equals": [{"Ref": "Environment"}, "prod"]}}
```

控制参数误绑到业务属性的修正见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)「调用方绑定与引用一致性」。

## 下游引用处置

被跳过资源的 `Ref`/`Fn::GetAtt` 引用项须携带与该资源同名且启用语义正确的 `Condition`，否则栈失败；资源组查询同理，仅返回属性集合不同。

1. **全模板引用清单**：查 `Fn::GetAtt` 第一元素为该角色逻辑 ID 的表达式与直接 `Ref` 该角色的位置，覆盖其他资源 Properties 与全部 Outputs（不能只看 Outputs）；逐项记录引用属性（`Arn`、`RoleId`、`RoleName` 等）、位置与条件状态（同条件/无条件/不同条件）。
2. **逐项择一处置并记录理由**，不同引用项可不同：
   - 同条件跳过：引用项只在新建角色的环境才有意义时，按上述条件规则一并跳过；被跳过资源自身的下游引用继续按清单追查，避免失败点后移。
   - 复用既有角色：引用项在该环境也必须存在、且设计上本就复用栈外既有角色时，由调用方经专用输入参数传入既有标识，引用处改为 `{"Ref": "<参数名>"}`。**标识语义核对**：`Arn` 与 `RoleId` 不可互替，需要哪种与调用方确认；该参数须是调用方为既有标识指定的专用输入，不得挪用新建角色的创建输入（`RoleName` 是角色名，不是 `Arn`/`RoleId`）或其他资源输入；既有角色须实际存在、策略允许预期主体扮演（云端核实）。
   - 随环境切换：同一引用项需在新建角色输出与既有标识间切换时，条件函数写法官方摘录未确认，先查[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)与官方定义，不臆造函数或取值。
   两分支均保留角色自身条件，不为消错删条件或强行创建。
3. **修正后重扫**：按第 1 步清单逐项确认处置已落地、无遗漏项，不用一句“已加条件”代替逐项结论；实际创建与输出以栈事件和返回为准。

依据：[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role) 的 `Fn::GetAtt` 返回值。
