# 按条件启用角色与资源组查询

产品入口与核心选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)。

## 何时采用

同一模板服务多个环境，由调用方用字符串参数选择是否创建[资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)或执行[资源组查询](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)。条件不成立的资源不会被创建或执行；适用于两类资源的任意条件组合。

## 依赖与配置判断

- 先声明 `String` 类型的环境参数（如 `Environment`），取值由调用方提供，可用 `AllowedValues` 限定取值。
- 在 `Conditions` 中为需要区分的环境值声明 `Fn::Equals` 条件：第一个操作数经 `Ref` 引用环境参数，第二个操作数为对应环境字面量；再把 `Condition` 关联到对应资源。最短常见示例：

```json
"Conditions": {
  "IsProduction": {"Fn::Equals": [{"Ref": "Environment"}, "prod"]}
}
```

- 引用条件资源属性的 Outputs 条目（`Fn::GetAtt`）必须携带与资源相同的 `Condition`。
- 通用条件语法、函数规范与 Outputs 结构见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 排查被条件跳过的角色的下游引用

症状：同一模板按环境参数决定是否新建 `ALIYUN::ResourceManager::Role`，某环境条件不成立、角色未被创建，但其他资源属性或 Outputs 仍无条件经 `Fn::GetAtt` 引用该角色的 `Arn`、`RoleId` 等返回属性（或直接 `Ref` 该角色），因引用不存在的资源而失败。按以下顺序核对，每个引用项都要落到条件核对结果与选型结论；条件启用的[资源组查询](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)同理，仅返回属性集合不同：

1. 先核条件链：调用方本次实际传入的环境参数取值 → `Conditions` 中 `Fn::Equals` 的比较字面量 → 参数 `AllowedValues` 是否包含该字面量（拼写、大小写一致）→ 角色所挂 `Condition` 名与 `Conditions` 声明逐字一致。任一环节不一致会让条件永远不成立、角色在所有环境被整体跳过，这是应先修正的配置错误，不是改用复用既有角色的理由。模板同时声明多个环境条件时，名称逐字一致还不够：须确认角色挂的是语义正确的那个条件——其 `Fn::Equals` 比较字面量对应调用方要求新建角色的环境取值；挂成另一个合法条件会把启用环境颠倒（该建的环境被跳过、不该建的环境反而创建），资源与输出各挂一个不同条件时尤其要查这一点。修正后再确认「角色未创建」是否为该环境的预期行为。
2. 逐项列出引用项：在整个模板中查找 `Fn::GetAtt` 第一元素为该角色逻辑 ID 的表达式与直接 `Ref` 该角色的位置，既查其他资源的 Properties，也查全部 Outputs，不能只看 Outputs；逐项记录引用的属性（`Arn`、`RoleId`、`RoleName` 等）、所在位置与条件状态（与角色同条件 / 无条件 / 不同条件）。任何缺少相同条件的引用项都是失败点。
3. 逐项在两种处置中择一并记录结论，同一模板内不同引用项可选不同处置，不要一刀切：
   - 同条件跳过：引用项只在「新建角色」的环境才有意义（如随新角色一起生效的配套配置或输出）。给引用项关联与角色完全同名的 `Condition` 一并跳过，条件名与 `Conditions` 声明逐字一致。对齐的前提是角色自身所挂条件已通过第 1 步的语义核对；若资源与输出各挂了不同的既有条件，先按调用方的启用语义判定哪一方挂错、修正挂错的一方再对齐，不要机械地把输出改成与资源相同的错误条件。被跳过资源自身的下游引用要继续按第 2 步追查，避免失败点只是后移一层。
   - 复用既有角色：引用项在该环境也必须存在，且该环境按设计本就应复用栈外既有角色（复用判断见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)的「何时采用」）。由调用方经输入参数传入既有角色标识，引用处改为 `{"Ref": "<参数名>"}`，不再引用被跳过的角色。核对标识语义与引用方用途一致：需要 `Arn` 的位置不能拿 `RoleId` 顶替，反之亦然，需要哪种标识与调用方确认、不臆断；引用处所 `Ref` 的参数须是调用方为既有角色标识指定的专用输入，逐项核对参数名与绑定，不得把新建角色的创建输入（如 `RoleName` 的输入——角色名不是 `Arn`/`RoleId`）或其他资源的输入挪来顶替；既有角色须实际存在、扮演策略允许预期主体扮演，这须云端核实，离线核对不能证明。角色资源自身的条件保留，不为消除报错而删条件或强行创建角色。
   - 同一引用项若需随环境在「新建角色输出」与「既有角色标识」间切换，所需条件函数写法未在官方摘录中确认，先查[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)与官方条件函数定义再落笔，不臆造函数或取值。
4. 修正后逐项回读：每个引用项写明核对结果（引用属性、原条件状态、选定处置及理由），重扫确认不再残留指向可能被跳过角色的无条件引用，不要用一句「已加条件」代替逐项结论。角色是否实际创建、输出是否可用，最终以栈事件与实际返回为准。

依据：`Arn`、`RoleId` 等为 [ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)中 `Fn::GetAtt` 的返回值；条件不成立时资源不创建、输出须同条件见上节，复用既有角色由调用方传入标识见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)。

## 易错边界

- 条件不成立时资源不存在；其他资源属性或 Outputs 若仍无条件经 `Fn::GetAtt` 引用被跳过资源的属性，会因引用不存在的资源而失败，角色与数据源都要逐项核对；排查顺序与处置选型见「排查被条件跳过的角色的下游引用」小节。
- 资源与输出关联的条件名须与 `Conditions` 中的声明一致；参数 `AllowedValues` 与条件比较值保持一致，避免条件永远不成立、资源被整体跳过。
