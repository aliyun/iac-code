# 新建与复用用户授权配置

返回 [AppFlow 产品入口](knowledge://clouds/aliyun/products/appflow/appflow.md)。

用户授权配置（官方称凭据管理，AuthConfig）保存访问外部系统所需的认证信息，如用户名、密码、API 密钥（[产品简介](https://help.aliyun.com/zh/compute-nest/appflow/)）。控制台配置执行动作节点时，可以选择已有凭证或新建凭证（[创建连接流](https://help.aliyun.com/zh/compute-nest/create-a-connection-flow)）；在 ROS 中对应两类操作：新建用写入型资源 `ALIYUN::AppFlow::UserAuthConfig`，复用已有配置用只读数据源 `DATASOURCE::AppFlow::UserAuthConfigs`。

## 新建授权配置：ALIYUN::AppFlow::UserAuthConfig

何时采用：需要在调用方已有的连接器下创建一份新授权配置，并把配置 ID 交给下游使用。

- 三项必填，缺一不可：`Properties.AuthConfig`（map，凭证/鉴权配置详情）、`Properties.AuthConfigName`（string，配置名称）、`Properties.ConnectorId`（string，已存在连接器的 ID）。官方属性表未列出可选属性，不虚构可选字段或补齐默认值。
- `AuthConfig` 的内部键结构由连接器的鉴权方式决定，离线资料未核实；写入前查官方 schema 或对应连接器文档：[ALIYUN::AppFlow::UserAuthConfig](https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-userauthconfig)。名称长度/字符约束同样未核实，需要时查 schema。
- 更新行为不同：官方属性表中 `AuthConfig`、`AuthConfigName` 允许更新，`ConnectorId` 不允许更新；栈更新要换连接器时不能直接改该属性，需按官方 schema 确认替换行为。
- 敏感鉴权内容建议整体引用 `Json` 类型参数，并按用户要求设置 `NoEcho: true` 避免栈信息回显；`NoEcho` 是 `Parameters` 下该参数定义内的元数据，不是资源属性。
- 输出属性（`Fn::GetAtt` 可取）：`AuthConfigId`（新建配置 ID）、`AuthConfig`（创建后的配置详情）。输入 `Properties.AuthConfig` 与输出 `AuthConfig` 同名不同义；输出类型与结构未核实，逐字段使用前查官方 schema。
- 最短局部片段（占位符交付时替换为用户指定名称；鉴权内容参数按上文用 `Json` 类型并按需 `NoEcho`）：

```json
"Resources": {
  "<AuthConfigLogicalId>": {
    "Type": "ALIYUN::AppFlow::UserAuthConfig",
    "Properties": {
      "AuthConfig": { "Ref": "<AuthConfigParam>" },
      "AuthConfigName": { "Ref": "<AuthConfigNameParam>" },
      "ConnectorId": { "Ref": "<ConnectorIdParam>" }
    }
  }
},
"Outputs": {
  "<AuthConfigIdOutput>": { "Value": { "Fn::GetAtt": ["<AuthConfigLogicalId>", "AuthConfigId"] } }
}
```

## 复用已有授权配置：DATASOURCE::AppFlow::UserAuthConfigs

何时采用：连接器下已存在授权配置（无论是否由本栈创建），模板只需读取其 ID 或详情。数据源只读取云上已有数据，不创建、不修改授权配置，本身也不依赖 Flow 资源。

- 必填 `Properties.ConnectorId`（string，不允许更新）；查询有结果的前提是该连接器下已存在授权配置。
- 可选 `Properties.AuthConfigNames`（list，不允许更新）按配置名称过滤，列表项为名称字符串，使用时条目数 1–20（Length Min 1 / Max 20）。
- 可选 `Properties.RefreshOptions`（string，三项属性中唯一允许更新）只在栈更新场景生效，枚举 `Always` / `Never`：`Always` 表示每次栈更新都重新查询刷新数据源，`Never` 表示栈更新时不刷新，默认 `Never`（[DATASOURCE::AppFlow::UserAuthConfigs](https://help.aliyun.com/zh/ros/developer-reference/datasource-appflow-userauthconfigs)）。
- 输入属性到模板参数类型的对应：`ConnectorId`（String）用 `String` 参数；`AuthConfigNames`（List）用 `Json` 参数承载名称字符串数组（1–20 项），不是逗号分隔字符串，也不承载鉴权内容；`RefreshOptions`（String）用 `String` 参数。三项中只有 `RefreshOptions` 有服务默认值 `Never`。
- 约束层级区分：资源 schema 的 `AllowedValues` 限定的是属性 `RefreshOptions` 的合法取值，由资源 schema 与服务端校验把关；参数上的 `AllowedValues`、`NoEcho`、`Default`、`Required`、`Label`、`Description`、`AssociationProperty` 是 `Parameters` 下该参数定义内的另一层字段，两层互不强制镜像。
- 参数定义只写调用方明确要求的字段：`Type` 按资源属性类型对应（见上一条），调用方为具体参数逐项列出取值时才写 `AllowedValues` 并逐字用其给定的值，要求遮蔽敏感输入时才写 `NoEcho: true`。调用方没有要求的字段一律不补——既不要把资源 schema 的枚举（如 `RefreshOptions` 的 `Always` / `Never`）自行镜像成参数 `AllowedValues`，也不要自行添加 `Required`、`Description`、`Label`、`AssociationProperty` 等元数据；多写的字段不会让模板更正确，反而偏离调用方规格。服务默认值 `Never` 同样不等于参数必须带 `Default`（[Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 泛化条件句不等于字段授权：调用方只泛泛要求「取值限制用 AllowedValues 表达」而未给任何参数列出具体取值时，条件不成立，所有参数都不写 `AllowedValues`；不要反推「至少一个参数应带枚举」，资源 schema 的枚举不是调用方指定的限制，也不凭「这类任务通常都带」的猜测补字段。泛化句与「仅使用要求的字段、不另加元数据」冲突时以后者为准；提交前逐个参数回读，每个字段都要能指到调用方的明确要求，指不到就删。
- 必填外部输入的落点是「不设 `Default`」：官方说明创建栈时用户未传值且模板未定义默认值即报错，这是必填的强制机制。`Required` 只在前端体现必填展示、不影响参数校验，`Label` / `Description` 也只影响控制台展示，它们都不能替代无 `Default`，也不是「必填」要求的第二个落点；只有调用方明确要求时才写这些字段（[Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 输出属性（`Fn::GetAtt` 可取）：`AuthConfigIds`（查询到的配置 ID 列表）、`AuthConfigs`（查询到的配置信息）。元素类型与内部结构未核实，逐字段使用前查官方 schema，不凭字段名推断。两者都是列表：下游需要单个凭据 ID 时用列表选取函数（如 `Fn::Select`，写法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)）取值，不要把整个列表填进只接受单个 ID 的属性，也不要用输入的名称列表代替返回的 ID 列表。凭据 ID 列表只能由 `Fn::GetAtt` 的 `AuthConfigIds` 取得，不要用 `Ref` 引用数据源自身来替代返回值（数据源 `Ref` 的返回值未核实）。

## 栈更新：改查询条件还是刷新查询结果

官方属性表的「允许更新」列给出明确分界：`ConnectorId`（必填）与 `AuthConfigNames`（最多 20 组名称）均不允许更新，只有 `RefreshOptions` 允许更新（[DATASOURCE::AppFlow::UserAuthConfigs](https://help.aliyun.com/zh/ros/developer-reference/datasource-appflow-userauthconfigs)）。栈更新时先分清两类诉求，再决定改什么：

- 改查询条件（换连接器、增删名称过滤列表）：直接修改 `ConnectorId` / `AuthConfigNames` 并期望原地更新生效是错误做法。官方属性表只标注「不允许更新」，未说明具体处置是替换重建还是更新报错；落模板前先用 `GetResourceType` 或官方 schema 核实该行为，再据核实结果选择变更路径，不臆断栈会自动重建并平滑切换查询目标。调整 `RefreshOptions` 解决不了这类诉求。
- 刷新查询结果（查询条件不变，凭据在栈外新增、轮换或删除）：只调整 `RefreshOptions`。默认 `Never` 在栈更新时不重新查询，`AuthConfigs` / `AuthConfigIds` 维持上一次查询的快照——凭据已在栈外变化时，下游引用这些输出拿到的仍是过期的凭据 ID 列表与详情；需要栈更新读取最新凭据时，显式改为 `Always`（枚举语义见上一节），并接受每次栈更新都重新查询。
- 两者不可互替：`Always` 只是按原有 `ConnectorId` / `AuthConfigNames` 重新执行查询，不会改变查询条件；改查询条件也不等于调整刷新策略。刷新只发生在栈更新时，不是实时同步；不执行栈更新，两种取值都不会重新读取云上变化。同时需要两者时分别处理，并先核实查询条件的更新行为。
- 选型判断：只要下游依赖 `AuthConfigIds` / `AuthConfigs` 的时效性、且凭据可能在栈外变化，就写 `RefreshOptions: Always`；只有确认接受上一次查询快照时才保留默认 `Never`。

## 同栈先创建、后查询与条件创建

- 数据源只能查到已创建成功的配置。属性或输出中通过 `Ref` / `Fn::GetAtt` 引用另一资源时，ROS 形成隐式依赖，先处理被引用方；先后顺序无法用属性引用表达时（如先新建授权配置再查询），用 `DependsOn` 指向写入资源。
- 条件创建授权配置或数据源时，资源与引用其输出的 `Outputs` 使用同一 `Condition`；条件不满足时数据源不执行查询，依赖其输出的其他资源或输出也应置于一致的条件之下。条件部署通用写法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 输入属性同样按资源各自核对：数据源的输入是 `ConnectorId` / `AuthConfigNames` / `RefreshOptions`，写入资源的已核实输入是三项必填 `AuthConfig` / `AuthConfigName` / `ConnectorId`；不要把写入资源的鉴权内容属性填进数据源，也不要把数据源的过滤/刷新属性写给写入资源。
- 资源逻辑 ID、参数名与 `Ref` 绑定以调用方明确给定的为准：`ConnectorId` / `AuthConfigNames` / `RefreshOptions` 是数据源 `Properties` 下的属性键，不是模板参数名；参数名在 `Parameters` 中定义（英文字母、数字，同一模板内唯一），经 `Ref` 绑定到属性。调用方已指定的逻辑 ID、参数名与绑定关系原样保留，其余参数按调用方给出的命名约定（如逻辑 ID 拼接属性原名）命名，不要把参数改名成属性名或资源类型名，也不要用资源类型名替换调用方给定的资源逻辑 ID：逻辑 ID 一变，按它拼接的参数名与 `Outputs` 中 `Fn::GetAtt` 的目标都会失配，三处必须同步核对（[Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 分清「业务名称」与「类型后缀」：调用方用某个业务名称指代要查询的对象（形如「<业务名称> 对应 AppFlow 的 UserAuthConfigs」）时，该业务名称就是这个资源的逻辑 ID；`UserAuthConfigs` 只是 `DATASOURCE::AppFlow::UserAuthConfigs` 的类型后缀（写入型是单数 `ALIYUN::AppFlow::UserAuthConfig`），不能因为句子里出现类型名就判定「逻辑 ID 未指定」而拿类型后缀当逻辑 ID。提交前按调用方给定的名称逐项回读参数名、属性引用、输出取值，以及条件挂在哪个资源与哪个输出上。
- `Fn::GetAtt` 必须指向对应资源自己的输出清单：新建资源取 `AuthConfigId` / `AuthConfig`，数据源取 `AuthConfigIds` / `AuthConfigs`，不得跨资源取属性；单数 `AuthConfigId` 与复数 `AuthConfigIds` 不可混淆。
- 授权配置信息若要写进 Flow 的 `Template` / `Parameters`，内部键与层级未核实，先查官方 schema，见[创建与更新 AppFlow 流程](knowledge://clouds/aliyun/products/appflow/flow-lifecycle.md)。
