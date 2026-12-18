# 创建资源管理角色

产品入口与核心选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)。

## 何时采用

栈内新建可被受信主体扮演的角色并随栈管理生命周期时用 `ALIYUN::ResourceManager::Role`，谁能扮演由 `AssumeRolePolicyDocument` 决定（只定受信主体，不证明操作权限）；仅确需受信主体扮演的身份时采用，诉求是单账号分组与分账、跨账号共享或多账号组织关系时，先按[按条件判断诉求是否需要资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/role-selection-by-condition.md)分流。附加权限策略等授权实现官方摘录未确认，需要时查官方定义，授权就绪判断见[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)。条件启用时的下游引用处置见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)；已部署栈改属性的原地生效与替换重建见[更新资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/update-role.md)；栈外存量角色只引用还是迁入栈管理的分流与保护顺序见[迁移栈外角色进栈与既有角色保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-role.md)。

## 依赖与配置判断

属性是 `Resources.<逻辑ID>.Properties` 下顶层字段，无嵌套配置对象。官方属性表共四项，必填仅 `RoleName`（string，角色名称）与 `AssumeRolePolicyDocument`（map，扮演角色的权限策略内容）；可选 `Description`（string，角色描述）与 `MaxSessionDuration`（integer，最大会话时间 3600–43200 秒，默认 3600，经参数传值时按该范围核对）。据此补齐即可，不必联网确认额外必填项。策略文档是 JSON 对象，经 `{"Ref": "<Json 参数名>"}` 传入，应只允许预期主体扮演；其内部结构属策略文档，不是 ROS 属性嵌套。

参数取舍：只写必填与调用方明确要求的属性、参数/输出字段、条件与依赖，指定值即使等于默认也显式写入；参数定义内只写被要求字段（`NoEcho`、`AllowedValues`、`MinValue`/`MaxValue` 等），不自行补范围、描述或元数据，写法见[ROS 模板结构（Parameters）官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)。「无默认值的必填参数」一律用不设 `Default` 表达（未传值且无默认值时 ROS 报错），不据此补写 `Required: true`：官方定义中 `Required` 只影响控制台参数配置页面的必填展示、不影响参数校验，调用方说「必填」「无默认值」是在描述输入契约而非点名该字段，只有逐字写出 `Required` 字段名时才写。敏感策略参数可设 `NoEcho: true` 防回显，敏感参数与策略全文不作栈输出。

依据：[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)的属性表、取值范围与返回值清单；该定义未覆盖的字段标「未核实，需查询官方 schema」，不据摘录推断。

## 可用输出

`Fn::GetAtt` 第二元素合法取值：`Arn`、`AssumeRolePolicyDocument`、`CreateTime`、`Description`、`MaxSessionDuration`、`RoleId`、`RoleName`、`UpdateDate`，常用 `RoleId`、`Arn`，如 `{"Fn::GetAtt": ["<角色逻辑ID>", "RoleId"]}`。不臆造未列出属性；官方摘录未给出 `Ref` 对该角色的返回值，需要标识时优先用上述输出，不假定 `Ref` 语义。

## 调用方绑定与引用一致性

- 调用方点名的逻辑 ID、参数名、输出名与引用表达式原样保留：点名名称即资源逻辑 ID（`Resources` 键逐字一致，即使是与类型无关的业务词），不是输出名；类型短名（如 `Role`）只属 `Type`。资源键、派生参数名前缀、`Fn::GetAtt` 第一元素与条件所挂资源用同一逻辑 ID，改名时同步全部引用。
- 句式辨认：调用方写「〈名称〉对应某产品的〈类型短名〉」（如资源管理产品的 `Role`）时，句首〈名称〉才是该资源的逻辑 ID，句尾类型短名只出现在 `Type`，不得倒置作资源键，也不得把句首名称当输出名或纯业务词而另拟资源键。调用方另行点名的输出条目属 `Outputs`，即使与该名称同前缀也不改资源键；只有确实未指名资源时才自拟逻辑 ID。误用类型短名作资源键会连带改错 `RoleName`、`Description`、`MaxSessionDuration` 的派生参数名前缀与 `Fn::GetAtt` 第一元素，回读须按调用方原名逐项核对全部引用，不能只改资源键。
- 未单独指定的参数按约定命名，常见为逻辑 ID 拼接属性原名；类型遵循资源定义：整数 `Number`（`MaxSessionDuration`）、对象及列表 `Json`（`AssumeRolePolicyDocument`）、字符串 `String`。
- 逐项绑定：`RoleName`、`Description`、`MaxSessionDuration` 各接自己的输入，`AssumeRolePolicyDocument` 接专用策略输入，不误用其他资源（如资源组查询）的输入。供 `Conditions` 比较的环境/交付开关参数不是业务输入（声明与语义见条件专题「条件链与语义核对」）；把它 `Ref` 进 `AssumeRolePolicyDocument` 等 map 属性提供不了策略内容，属误绑。只把该属性改回按约定命名的 `Json` 策略参数；控制参数及其 `Conditions` 引用须保留。
- 输出经 `Fn::GetAtt` 取实际返回属性（角色 ID 用 `RoleId`），第一元素用该逻辑 ID，不直接引用资源自身；输出条目只写要求字段与正确性必需的关联，不补输出级 `Description`、`Label`（资源属性 `Description` 是角色描述，与输出元数据无关；通用最佳实践要求输出定义 `Label`，调用方限定字段时以调用方约束为准）。完整字段见[ROS 模板结构官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
