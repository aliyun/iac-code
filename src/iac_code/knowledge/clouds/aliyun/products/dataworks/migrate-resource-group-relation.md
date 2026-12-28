# 迁移既有工作空间与资源组绑定

新建字段与引用见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。

## 既有绑定迁移决策

外部绑定入栈前须核实导入能力。改绑涉及不可更新的输入，需新建关联。

未部署的草稿或本次新增绑定按[创建前定稿两项必填输入](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)处理。

逐项前置检查：

1. **绑定双方取值与类型**：确认整数型工作空间 ID 与 String 资源组唯一标识；空间 ID 回到 Project 创建返回或已确认的外部来源核对，资源组标识可来自外部已确认值或同栈 `ALIYUN::DataWorks::ResourceGroup` 的 `Id`，创建条件见[创建 DataWorks 通用资源组](knowledge://clouds/aliyun/products/dataworks/create-resource-group.md)，不凭格式或名称猜测。
2. **归属证据**：产品侧是否确有该绑定（看实际绑定现状，不看旧模板里的声明）；绑定与关联声明的归属是本栈、外部流程还是不明，不明按外部处理；栈内是否已声明同一绑定对。
3. **核实能力**：查[当前资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)、[支持偏差检测和资源导入的资源类型](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)和[DataWorks 产品文档](https://help.aliyun.com/zh/dataworks/)确认查询、导入、重复声明、解绑与改绑行为。未核实前保留原关系，仅引用已确认标识。
4. **旧关联处置与下游影响**：旧关联保留还是移交，依赖该绑定的任务与资源是否要改绑，切换、验证与回滚窗口是否具备；按条件创建时资源与输出条件一致。
5. **按诉求分支**：配置入栈在完成上述核对且能力核实允许后才声明。**改绑走新建，不走更新**：创建前一次定稿新的空间 ID 与资源组唯一标识（新逻辑 ID 或新栈）。删除旧关联是否解绑未核实，先核实删除语义与产品侧改绑路径，经业务确认后再处置；不把删栈当解绑手段，也不“先更新失败再删栈重建”。
6. **移除声明或删栈前先核实语义**：先按[资源与 `DeletionPolicy` 说明](https://help.aliyun.com/zh/ros/user-guide/resources)、[从资源栈移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)确认动作，再用更改集审阅是保留、替换还是删除；`Retain` 只保留资源本身，不证明产品侧绑定关系保留，也不是已核实的解绑保护，接管与保护清单见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。无法确认时不动既有声明。
7. **验收**：按[DataWorks 产品文档](https://help.aliyun.com/zh/dataworks/)确认查询入口，核对实际绑定。关联没有 `Fn::GetAtt` 输出，参数回显和栈事件不能证明绑定生效。
