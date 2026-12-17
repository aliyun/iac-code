# 为 FC3 函数绑定 VPC 调用来源

返回入口：[函数计算 FC ROS 产品参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

何时采用：需要把某个 FC 3.0 函数的直接调用限制到指定 VPC，或把 FC 2.0 服务级 `VpcBindings` 的调用限制承接到 FC 3.0 时，使用 `ALIYUN::FC3::VpcBinding`（[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-vpcbinding)）。该类型官方定义为“创建 VPC 绑定”，是按函数声明的独立资源，不是函数上的一个属性；FC 3.0 没有服务层，原服务级限制不再写在共享配置里，而是按函数逐一声明。旧版服务级 `VpcBindings` 的语义与列表上限见[使用 FC 2.0 服务与查询别名](knowledge://clouds/aliyun/products/fc3/use-fc2-service-and-aliases.md)。下文属性名均指资源 `Properties` 下的字段。

## 先分清 VpcConfig 与 VPC 绑定

- 出方向（函数访问 VPC 内资源）：写在 `ALIYUN::FC3::Function` 的 `VpcConfig`，用 VPC、交换机与安全组建立 ENI，写法见[部署 FC3 函数](knowledge://clouds/aliyun/products/fc3/deploy-fc3-function.md)。
- 直接调用来源：用 `ALIYUN::FC3::VpcBinding` 单独声明。
- 两者互不替代：只给函数配 `VpcConfig` 不等于承接了旧服务的调用限制；只声明绑定也不会让函数获得访问 VPC 内资源的网络能力。
- FC 2.0 把 `VpcConfig` 与 `VpcBindings`（服务级调用限制）都放在服务级；迁移时前者落到函数属性，后者落到独立绑定资源，不要整段照搬服务级写法。
- 配置生效后，公网和其他 VPC 的直接调用会被拒绝，绑定适用于私网 HTTP 与 HTTPS 接入点。**触发器发起的调用不受 VPC 绑定影响**。如果需求限制全部调用入口，须单独核对既有触发器的事件来源和权限。部署后分别验证直接调用的来源限制和保留的触发器行为，见[函数计算网络配置](https://help.aliyun.com/zh/functioncompute/configure-network-settings)。

## 属性与更新限制决定迁移方式

- `FunctionName`：字符串，必填，不允许更新，指定被绑定的函数；目标函数须已存在——先于栈存在，或由 `ALIYUN::FC3::Function` 随栈创建。
- `VpcId`：字符串，可选，不允许更新，指定 VPC 实例 ID。
- 两个属性都不可更新，更换目标函数或更换绑定 VPC 不能原地改值：须按“替换”（声明新绑定、移除旧绑定）而非“更新”规划变更（见下方迁移处置清单）；ROS 对不可更新属性的具体替换时序以官方文档与部署结果为准，本页不推断。
- 该资源用单个字符串 `VpcId` 声明一个 VPC，不是 FC 2.0 服务级 `VpcBindings` 那样的列表；需要覆盖多个 VPC 时的声明方式与配额官方摘录未说明，先查官方文档确认，本页不推断。

## 绑定既有函数时保护既有资源

- 复用既有函数时只声明 `ALIYUN::FC3::VpcBinding`，`FunctionName` 由参数传入并用 `Ref` 引用，栈内不声明 `ALIYUN::FC3::Function`、`ALIYUN::FC3::Trigger` 等资源，避免重建或接管既有函数与触发器（触发器接法见[专题](knowledge://clouds/aliyun/products/fc3/attach-fc3-trigger.md)）。保留的触发器仍可按原配置调用函数。删除栈只影响栈内绑定，不影响既有函数与 VPC 本身。
- 新增绑定是增量变更：保留既有资源声明、既有参数名与下游引用不变，只为绑定新增它自己的资源与输入；不要因新增绑定而改名既有参数，或把既有输出改挂到别的资源。
- 调用方明确给出的资源逻辑 ID、参数名与引用表达式优先于本页示例：只改被指定属性的引用表达式，被替换下来的原参数保留声明（除非明确要求删除），其余参数名、字段值与下游引用逐项不变。写完后逐个资源核对 `Resources` 键、属性引用与输出 `Fn::GetAtt` 指向同一个绑定资源，确认没有把函数、触发器等其他资源或参数的输入误挂到绑定上。
- 分清两层契约：`FunctionName`、`VpcId` 的必填与允许更新约束由 `VpcBinding` 资源 Schema 决定；参数与输出层的字段（`Description`、`AssociationProperty`、`AllowedValues`、`NoEcho`、`Required` 等）不是资源必填属性，调用方未指定就不自行添加，避免把契约外字段带入变更集。
- “必填输入参数”靠**不设 `Default`** 表达：创建栈时，未提供参数值且模板没有默认值会报错。更新栈时，若请求设置 `UsePreviousParameters: true`，省略的参数可沿用已提供过的值。对于没有模板默认值的参数，若本次无法复用旧值，就须显式传值。见 [UpdateStack 参数说明](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)。
- `Required` 不是必填约束：官方文档明确该字段“仅在前端体现效果，并不影响参数的验证”，只改变控制台表单的必填标记。写 `"Required": true` 不会让参数变为必填，也不能替代不设 `Default`；调用方要求“必填参数”指的是无默认值，不是要求添加该前端字段，未明确指定时不写入。参数层字段的定义与校验语义查 [ROS Parameters 参数定义](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- 同栈新建函数时，`FunctionName` 用 `Fn::GetAtt` 取函数资源的 `FunctionName`（与[触发器专题](knowledge://clouds/aliyun/products/fc3/attach-fc3-trigger.md)的关联写法一致），让绑定依赖函数先创建；`Ref` 的返回值以官方 Schema 为准，不硬编码函数名。
- `VpcId` 由参数 `Ref` 传入或引用 VPC 资源输出，不硬编码实例 ID。
- 按环境启用或停用绑定时，绑定资源与引用它的输出用同一 ROS `Condition` 控制是否生效，而不是增删属性值；模板中已有满足语义的条件定义时直接复用其条件名，不另建同义条件，条件写法以 ROS 官方文档为准。
- 选哪个条件要读 `Conditions` 中的表达式（如 `Fn::Equals` 比较的参数与取值）来判断启用语义，不能按条件名望文生义；未被引用的既有条件与参数定义保留原样，不因这次没有引用就删除。

最短局部片段（占位符，仅示意资源与引用层级）：

```json
"Type": "ALIYUN::FC3::VpcBinding",
"Properties": {
  "FunctionName": { "Ref": "<既有函数名参数>" },
  "VpcId": { "Ref": "<VPC参数>" }
}
```

## 核对绑定结果

- `Fn::GetAtt` 在该资源上可取 `VpcId`；需要核对绑定结果时把它写入 `Outputs`，例如 `{ "Fn::GetAtt": ["<绑定逻辑ID>", "VpcId"] }`。
- `VpcId` 为可选属性，需要以输出核对绑定 VPC 时在创建时显式提供该属性。
- 不要索取未在官方返回值中列出的属性（如函数名或绑定 ID）；创建资源与只读数据源的返回属性各自独立，按各自官方 Schema 核对。
- FC 2.0 服务输出的 `VpcId` 是服务 `VpcConfig` 接入的 VPC（出方向），不是调用绑定；核对调用限制取 VpcBinding 的 `VpcId`，不要用服务或函数的输出、数据源查询结果替代。
- 输出与下游引用须指向实际声明的绑定资源；替换绑定后同步核对引用目标，避免悬空引用或误指向函数、服务资源。

## 迁移处置清单

1. 盘点旧服务 `VpcBindings` 中的 VPC 与受影响函数，确认哪些函数仍需限制调用来源。
2. 每个目标函数在 FC 3.0 用独立的 `ALIYUN::FC3::VpcBinding` 声明，函数名按“复用既有函数”或“同栈新建”选择引用方式，并确认目标函数在部署时已存在。
3. 函数确需访问 VPC 内资源时，另在函数上配置 `VpcConfig`，不要用绑定代替。
4. 变更目标函数或绑定 VPC 时走替换流程，不原地改值；创建前定好新的函数名与 VPC ID，评估旧绑定删除到新绑定建成之间调用来源限制的空窗及对业务的影响，替换时序由部署方确认。
5. 需要核对时用 `Fn::GetAtt` 输出 `VpcId`，在目标环境验证直接调用的来源限制。若函数另有触发器，逐个核对触发入口是否符合迁移后的访问要求。

## 易错边界

- 把绑定写成 `ALIYUN::FC3::Function` 的属性，或沿用服务级 `VpcBindings` 的列表写法。
- 把 `VpcConfig` 当作调用限制，迁移后漏掉调用来源约束。
- 直接修改 `FunctionName` 或 `VpcId` 并期望原地更新。
- 为绑定既有函数而在栈内重新声明函数，导致既有函数与其触发器被重建。
- 绑定资源的键、参数引用与输出 `Fn::GetAtt` 目标彼此不一致，或把函数、触发器的输入误挂到绑定上。
- 为表达“必填输入”而给参数添加 `"Required": true`（该字段仅影响前端显示，必填语义由不设 `Default` 决定，见上文两层契约）。
- 本页未覆盖的字段与语义先查官方 Schema 再写入模板。
