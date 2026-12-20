# WAF 3.0 实例复用与栈生命周期

返回[Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页适用于部署前已知账号存在 WAF3 实例（包括非 ROS 创建），需要决定复用还是新购，以及栈后续能否更新或删除该实例。事实依据为[ALIYUN::WAF3::Instance 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)。新购后的计费、版本、订阅与地域见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)；模板字段与输出核对见[WAF 3.0 实例模板属性与输出核对](knowledge://clouds/aliyun/products/waf/waf-instance-template.md)；存量 WAF 2.0 与两代共存限制见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)。

## 先按存量状态选择复用路径

- 先核对账号内实际 WAF3 实例的状态、规格与已接入或计划接入的防护对象，再决定路径：状态、规格与防护对象可满足业务时，接入新防护对象复用该实例，不重复购买；不能满足业务，或调用方明确要求本栈唯一新建时，才新购。
- 这是业务前置判断，不由 `IgnoreExisting` 代替。`IgnoreExisting` 只描述 ROS 创建与栈生命周期行为，不能弥补规格不足、状态异常或账号售卖限制。
- 已知存量是 WAF 2.0 时，不能直接用本页的 WAF3 复用结论绕过同账号 2.0/3.0 不共存限制；先按旧版专题处理升级或迁移。

## 再核 IgnoreExisting 的条件语义

`IgnoreExisting` 为 Boolean，可选，官方属性表标注不允许更新。按官方资源文档逐项核对：

- `false`：ROS 执行唯一性检查；账号已有 WAF3 实例时创建报错。适合要求本栈唯一新建、且账号确无可用 WAF3 实例的场景。
- `true`：ROS 不检查唯一性；账号已有 WAF3 实例时忽略创建，不另购一套；如果该 WAF3 实例不是 ROS 创建的，实例在更新和删除阶段被忽略，本栈不能更新或删除它。
- 官方未描述 ROS 创建的既有 WAF3 实例在 `true` 下的更新/删除行为，不推断其生命周期；需要该结论时查官方资源文档或 ROS `GetResourceType`，仍无依据则标为未核实。
- `IgnoreExisting` 不是升级、退订、关闭、替换、切换计费或重复新购开关；退订、关闭与释放边界见购买专题「退订与关闭边界」，存量模板改计费的迁移决策见[WAF 3.0 实例计费迁移与存量保护](knowledge://clouds/aliyun/products/waf/waf-instance-billing-migration.md)。

## 保护生产实例：更新前预览与删除策略

何时采用：存量实例已接入生产域名，任何可能改动该实例资源的栈更新、移除资源或删栈之前，先确认栈会怎样处置实例再执行。

- 更新前用更改集预览：更改集在更新生效前预览本次操作是否会删除或替换关键资源，只有执行更改集成功后变更才真正生效（[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)）。改写 `PayType`、`IgnoreExisting` 等不允许更新的属性时，用预览确认本次实际动作，不要按「改字段即生效」「替换必然无损」推断；预览不改变这些属性不可更新的结论，也不保证已接入域名与防护配置随替换保留。
- 删除策略决定实例存续：`DeletionPolicy` 是资源级属性，写在资源对象下、与 `Type`/`Properties` 同级。`Retain` 表示从栈移除资源或删栈时保留实例本身，`Delete` 表示连同实例删除；删栈时 `Retain` 的资源一定保留，`Delete` 的资源是否保留由 `DeleteStack` 的 `RetainResources` 决定（[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)、[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)）。需要保留生产实例时显式声明 `Retain`：官方移除资源流程把「未设置 `DeletionPolicy`」与「设置为 `Delete`」同等对待，两者都需在移除时显式指定 `RetainResources` 才保留资源，不要指望未设置即默认保留。
- 保留不等于释放，也不等于停止计费：`Retain` 只改变栈的处置，实例仍在 WAF 侧存在、按原计费方式继续计费，并继续占用账号 WAF3 唯一性。因此「保留旧实例 + 新购另一计费实例」仍会冲突；释放只能走退订/关闭，见购买专题「退订与关闭边界」。
- 非 ROS 创建的实例在 `IgnoreExisting: true` 下于更新和删除阶段被忽略，删除策略不是接管或释放它的手段；其变更与释放仍在 WAF 侧按官方操作处理。
- 更改集与删除策略都不切换计费：计费迁移决策与存量核对清单见[WAF 3.0 实例计费迁移与存量保护](knowledge://clouds/aliyun/products/waf/waf-instance-billing-migration.md)。

## 可核对回答与操作边界

- 回答分两层：先给「复用还是新购」的业务结论，再给「栈能否更新/删除」的生命周期结论；两层都说明依据，不用其中一个结论替代另一个。
- 复用非 ROS 创建实例并设置 `true` 时，记录实际实例状态、创建方式与 `IgnoreExisting` 取值；不要同时要求栈更新或删除该实例，也不要把栈成功创建解释为栈已接管该实例。
- 需要修改或释放非 ROS 创建的复用实例时，在 WAF 侧或账号侧按对应官方操作处理，不把希望寄托在栈更新/删除；退订与关闭见购买专题。
- `false` 遇已有实例报错属账号与售卖侧信号，不是字段错误；不要改属性名、换代际或重试绕过。确需唯一新建且账号已有实例时，先处理业务上的复用或存量实例，再回到模板。

## 易错边界

- 只看 `IgnoreExisting: true` 就称为复用，未核对存量实例状态、规格与防护对象是否满足业务。
- 把 `false` 的唯一性报错当作模板错误，反复重试或修改无关字段。
- 期望 `true` 让栈更新/删除非 ROS 创建实例；官方明确该实例在更新和删除阶段被忽略。
- 把 `IgnoreExisting` 当作升级、退订、关闭、替换、切换计费或重复新购开关。
- 对 ROS 创建实例的更新/删除行为作无依据推断，或把 WAF 2.0 存量直接套用 WAF3 复用路径。
- 跳过更改集预览就更新或删掉承载生产域名的栈；把 `DeletionPolicy: Retain` 当退订或计费切换，忽略保留实例仍计费、仍占唯一性，新购第二套仍冲突。
