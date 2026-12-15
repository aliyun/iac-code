# 项目输入条件与输出引用

产品入口：[智能语音交互 NLS](knowledge://clouds/aliyun/products/nls/nls.md)。

## 何时采用

- 用 `ALIYUN::NLS::Project` 新建项目，调用方已显式指定部分模板参数名、取值绑定或资源逻辑 ID，其余输入未单独指定，下游还需引用项目标识时，按本页判断输入条件与输出引用边界。
- 属性名、参数名、逻辑 ID 是三个不同概念：资源属性固定为 `Name`、`ProjectType`、`SdkType`、`Description`，写在 `Properties` 下；参数名由调用方决定；逻辑 ID 是 `Resources` 的键。不要把属性名当参数名，也不要按参数名反改属性。必填项、枚举与不可更新边界见[选择 NLS 项目类型与 SDK 类型](knowledge://clouds/aliyun/products/nls/select-project-type-and-sdk.md)。

## 输入条件：显式绑定优先

- 调用方给出的资源逻辑 ID、参数名、输出名与引用目标全部逐字保留。逻辑 ID 是业务标识，可以与资源类型短名不同；不要为贴近类型名或“更直观”而重命名。
- 定位逻辑 ID：逐句扫描“<标识> 对应 <某产品的某资源类型>”“新建名为 <标识> 的 <类型>”等陈述句，句中的标识就是资源逻辑 ID，通常为英文 CamelCase 记号，兼作普通动词或看似描述也不据此排除；开篇中文业务场景描述是背景，资源类型短名只确定 `Type`，Outputs 输出名是另一字段，都不是逻辑 ID。默认参数前缀与 `Fn::GetAtt` 第一元素都从这个逻辑 ID 派生；全文确无这类句子时才自行命名，且拼接与全部引用使用同一个逻辑 ID。
- 判断显式参数名：只有调用方以参数身份写出名称（如“参数 <名>”“通过 <名> 参数传入”“通过某参数交付某属性”），才算指定。业务文字中的英文标识若逐字等于本资源属性名之一，一律先按属性名解读：要求补齐或另传某属性，即使直接写英文属性名、即使附带取值限制，也不构成对参数名的指定，仍按默认命名生成参数；取值限制（如 `AllowedValues`）约束的是承载该属性的参数，与该参数叫什么无关。不要按“写了英文名就是参数名、写了中文名才是属性”来区分。属性名与参数名恰好同名时不要据此反推绑定；显式参数名可任意、不遵循默认前缀，不要用其前缀反推资源逻辑 ID。
- 已显式绑定的输入直接沿用该绑定：属性通过 `{"Ref": "<调用方指定的参数名>"}` 接入，该参数在 `Parameters` 中只声明一次，不再为同一属性生成默认命名的参数，让两个参数竞争同一输入。调用方直接绑定固定字面量的输入同样不生成参数。
- 仅对未单独指定参数名的输入，按调用方约定的默认命名规则生成参数，同样只声明一次。常见约定为“资源逻辑 ID + 属性原名”拼接，例如逻辑 ID `MyNls` 的 `ProjectType` 输入可命名 `MyNlsProjectType`；这是防多资源输入重名的命名约定，不是 ROS 强制规则，业务另有约定时以业务为准。拼接前缀取已确定的逻辑 ID，不要先改逻辑 ID 再拼参数名，也不要用类型短名替代逻辑 ID 作前缀；若拼出的参数名出现类型短名与属性名生硬重复，先回查逻辑 ID 是否误取了类型短名，而不是给参数另起别名。
- 属性映射的左侧只能是 `Name`、`ProjectType`、`SdkType`、`Description` 之一，右侧才是参数引用或字面量；把参数名写成 `Properties` 的键或把属性名写进 `Parameters` 都会让映射错位。一个属性只由一个参数或字面量提供取值：显式参数与默认生成的参数并存时，删除默认生成的那一个。只清理本次自行生成的多余声明；调用方要求保留的原参数即使改绑后不再被引用也逐字保留。
- 参数类型跟随资源定义的属性类型：[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)中本资源四个属性均为 String，承载参数按 String 声明，不要因为命名习惯或通用类型规则改成 Number、Json；项目没有对象、列表或嵌套属性。
- 多资源模板中逐个资源核对绑定归属：某资源的显式绑定只作用于该资源的属性，不要把另一资源的输入参数误接到本项目属性上。其他 NLS 资源、API/SDK 或调用侧配置（`AppKey`、访问令牌、模型配置等）的输入不属于本资源，不要混进项目的属性或参数集合。

## 参数定义：必填语义与字段集合

- 两种“必填”不要混为一谈：属性必填由[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)决定，指 `Properties` 必须给出取值；参数必填指部署时必须由调用方传值，在 ROS 中通过**不写 `Default`** 表达。按[ROS 模板结构说明](https://help.aliyun.com/zh/ros/user-guide/overview-10)，未设默认值的参数在创建资源栈时必须传入实参，否则报错，不需要再附加字段来“声明必填”；`Required` 只影响控制台前端展示、不参与校验，写 `Required: true` 不能使参数变为必填，也不能让带 `Default` 的参数变成必填。
- 参数定义的字段集合以调用方给定为准：只写 `Type`（跟随属性类型）加上业务明确指定的约束字段（如 `AllowedValues` 及其取值顺序、按要求开启的 `NoEcho`）。不要为“更完整”“更保险”“可读性”附加未被要求的 `Required`、`Default`、`Description`、`Label`、`AssociationProperty`、`AssociationPropertyMetadata` 等展示或元数据字段；被要求的元数据写在 `Parameters` 下对应参数的定义内，不要放到参数定义之外。参数元数据 `Description` 与资源 `Properties` 下的 `Description` 属性是两回事，两者都只在被要求时写入。
- 业务要求取值逐项由外部输入时，对应参数不设 `Default`；取值限制只放在真正承载该属性的参数上，`AllowedValues` 的取值与顺序逐字沿用业务要求，并与官方枚举核对，不要另建一个未被引用的参数存放限制，见[选择 NLS 项目类型与 SDK 类型](knowledge://clouds/aliyun/products/nls/select-project-type-and-sdk.md)。
- 无默认值、限定取值的 String 入参，局部写法：

```json
{"Type": "String", "AllowedValues": ["<业务允许的取值>"]}
```

## 输出引用边界

- 当前[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)确认的 `Fn::GetAtt` 输出属性只有 `AppKey` 与 `ProjectId`。局部写法：

```json
{"Fn::GetAtt": ["<本栈项目资源逻辑ID>", "ProjectId"]}
```

- 第一个元素必须是本栈已声明的 `ALIYUN::NLS::Project` 资源逻辑 ID，逐字等于 `Resources` 的键和调用方指定的逻辑 ID（不是类型短名，也不是输出名）；第二个元素逐字使用官方输出属性名，不要臆造 `AppKey`、`ProjectId` 之外的属性名。
- `Name`、`Description` 等输入属性不是返回值，`ProjectName`、`Id` 之类变体不在官方返回属性之列；资源自身也不等于项目 ID，需要项目 ID 时用 `Fn::GetAtt` 取 `ProjectId`。资源 `Ref` 的返回语义未在当前资源定义中列出，业务依赖返回值时先查官方定义；未确认前优先使用已确认的 `Fn::GetAtt` 输出。
- 输出必须读取资源实际返回的属性，不要用输入参数替代资源返回值（例如把名称参数的 `Ref` 当作项目 ID 输出）；调用方传入的名称或类型不是创建结果。
- `ProjectId` 是项目 ID，`AppKey` 是调用侧标识项目的键；按下游实际需要的标识输出，调用侧用 `AppKey` 时不要只输出 `ProjectId`。
- 输出属性以实际使用的资源类型的定义为准：创建型资源与只读查询类资源支持的返回属性不同，不要把其他类型的输出属性套到 `ALIYUN::NLS::Project` 上；涉及其他 NLS 资源类型时先查其资源定义或 `GetResourceType`。
- 项目条件化创建时，引用其输出的 Outputs 挂接与资源相同的条件，见[按环境条件化创建 NLS 项目](knowledge://clouds/aliyun/products/nls/conditional-deployment.md)。

## 交付前回读

交付前逐项回读核对：逻辑 ID 逐字等于调用方陈述句给出的标识，默认参数前缀、`Fn::GetAtt` 第一元素、`Condition` 与 Outputs 的引用目标都从该键派生且各处一致；每个显式参数恰好声明一次、对应属性用 `Ref` 引用且无默认参数竞争，未指定输入按约定命名、类型与资源定义一致；参数只含 `Type` 与业务指定字段，要求外部输入的没有 `Default`，`AllowedValues`、`NoEcho` 等落在正确参数上且无遗漏；属性映射左侧是四个属性名之一、右侧参数确属本资源该属性，必填属性全部有取值来源，未要求的可选属性不补参数；`Parameters` 键集合 = 显式指定参数（含仅被条件引用的开关参数）∪ 未指定输入的默认参数 ∪ 调用方要求保留的原参数，每个声明都有实际引用或属于调用方明确要求保留的原参数，没有自行生成的多余或重复声明；输出只用官方确认的 `AppKey`、`ProjectId`，经 `Fn::GetAtt` 指向本栈逻辑 ID，不用 `Ref` 或输入参数冒充返回值。任何命名调整后重新核对全部引用目标；模板语法校验通过不能替代上述逐项对应关系核对。

## 容易踩的坑

- 把与资源类型并列的英文业务标识误读为动词或描述，改从场景描述、类型短名、输出名或参数名前缀反推逻辑 ID，默认参数前缀、`Fn::GetAtt` 与输出引用随之整体错位——模板语法校验仍可能通过，必须按上节逐项回读。
- 把业务文字中附带取值限制的英文属性名当成显式参数名，跳过默认命名，参数键不再等于逻辑 ID + 属性原名，`Ref` 绑定随之偏离调用方约定；取值限制只决定参数带什么约束，不决定参数名。

## 官方资料

- [ALIYUN::NLS::Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)
- [创建和管理智能语音交互项目](https://help.aliyun.com/zh/isi/user-guide/manage-projects/)
- [ROS 模板结构说明：Parameters 字段语义与必填性](https://help.aliyun.com/zh/ros/user-guide/overview-10)
