"""
Proof Solver Engine

Automatically solves TFL and FOL proofs using natural deduction.
Generates step-by-step solutions following forallx Cambridge proof system.

Inference Rules:

BASIC RULES:
- R (Reiteration): φ ⊢ φ

CONJUNCTION:
- ∧I (Conjunction Introduction): φ, ψ ⊢ φ ∧ ψ
- ∧E (Conjunction Elimination): φ ∧ ψ ⊢ φ and φ ∧ ψ ⊢ ψ

DISJUNCTION:
- ∨I (Disjunction Introduction): φ ⊢ φ ∨ ψ
- ∨E (Disjunction Elimination): φ ∨ ψ, [φ ⊢ χ], [ψ ⊢ χ] ⊢ χ

CONDITIONAL:
- →I (Conditional Introduction): [φ ⊢ ψ] ⊢ φ → ψ
- →E / MP (Modus Ponens): φ → ψ, φ ⊢ ψ

BICONDITIONAL:
- ↔I (Biconditional Introduction): [φ ⊢ ψ], [ψ ⊢ φ] ⊢ φ ↔ ψ
- ↔E (Biconditional Elimination): φ ↔ ψ, φ ⊢ ψ and φ ↔ ψ, ψ ⊢ φ

NEGATION:
- ¬I (Negation Introduction / Reductio): [φ ⊢ ⊥] ⊢ ¬φ
- ¬E (Negation Elimination): φ, ¬φ ⊢ ⊥
- ⊥E (Ex Falso Quodlibet): ⊥ ⊢ φ

DERIVED RULES:
- DN (Double Negation Elimination): ¬¬φ ⊢ φ
- DNI (Double Negation Introduction): φ ⊢ ¬¬φ
- MT (Modus Tollens): φ → ψ, ¬ψ ⊢ ¬φ
- DS (Disjunctive Syllogism): φ ∨ ψ, ¬φ ⊢ ψ and φ ∨ ψ, ¬ψ ⊢ φ
- HS (Hypothetical Syllogism): φ → ψ, ψ → χ ⊢ φ → χ
- CD (Constructive Dilemma): (φ → ψ), (χ → ω), (φ ∨ χ) ⊢ (ψ ∨ ω)

REPLACEMENT RULES (Equivalences):
- DeM (DeMorgan's Laws):
    ¬(φ ∧ ψ) ⊣⊢ (¬φ ∨ ¬ψ)
    ¬(φ ∨ ψ) ⊣⊢ (¬φ ∧ ¬ψ)
- Comm (Commutation):
    (φ ∧ ψ) ⊣⊢ (ψ ∧ φ)
    (φ ∨ ψ) ⊣⊢ (ψ ∨ φ)
- Assoc (Association):
    ((φ ∧ ψ) ∧ χ) ⊣⊢ (φ ∧ (ψ ∧ χ))
    ((φ ∨ ψ) ∨ χ) ⊣⊢ (φ ∨ (ψ ∨ χ))
- MI (Material Implication):
    (φ → ψ) ⊣⊢ (¬φ ∨ ψ)
- Trans (Transposition / Contraposition):
    (φ → ψ) ⊣⊢ (¬ψ → ¬φ)
- Exp (Exportation):
    ((φ ∧ ψ) → χ) ⊣⊢ (φ → (ψ → χ))
"""

from dataclasses import dataclass, field
from typing import Optional, Union
from enum import Enum
import itertools

from .parser.tfl_parser import (
    TFLParser, ASTNode, Atom, TruthValue, Negation, BinaryOp
)


@dataclass
class ProofLine:
    """A single line in a proof."""
    line_number: int
    formula: ASTNode
    justification: str
    dependencies: list[int] = field(default_factory=list)
    subproof_level: int = 0
    assumption: bool = False

    def to_dict(self) -> dict:
        return {
            "line_number": self.line_number,
            "formula": self.formula.to_string(),
            "formula_ast": self.formula.to_dict(),
            "justification": self.justification,
            "dependencies": self.dependencies,
            "subproof_level": self.subproof_level,
            "assumption": self.assumption
        }


@dataclass
class Subproof:
    """A subproof (for conditional proof, reductio, etc.)"""
    assumption: ASTNode
    lines: list[ProofLine] = field(default_factory=list)
    conclusion: Optional[ASTNode] = None


@dataclass
class Proof:
    """A complete proof."""
    premises: list[ASTNode]
    conclusion: ASTNode
    lines: list[ProofLine] = field(default_factory=list)
    is_valid: bool = False
    error_message: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "premises": [p.to_string() for p in self.premises],
            "conclusion": self.conclusion.to_string(),
            "lines": [line.to_dict() for line in self.lines],
            "is_valid": self.is_valid,
            "error_message": self.error_message
        }


class ProofSolver:
    """
    Automatic proof solver using backward chaining with natural deduction.
    """

    def __init__(self):
        self.parser = TFLParser()
        self.max_depth = 20  # Prevent infinite loops
        self.line_counter = 0

    def solve(
        self,
        premises: list[str],
        conclusion: str,
        logic_type: str = "TFL"
    ) -> Proof:
        """
        Automatically solve a proof.

        Args:
            premises: List of premise formulas as strings
            conclusion: Conclusion formula as string
            logic_type: "TFL" or "FOL"

        Returns:
            Proof object with step-by-step solution
        """
        try:
            # Parse inputs
            parsed_premises = [self.parser.parse(p) for p in premises]
            parsed_conclusion = self.parser.parse(conclusion)

            # Initialize proof
            proof = Proof(
                premises=parsed_premises,
                conclusion=parsed_conclusion,
                lines=[]
            )

            # Add premises
            self.line_counter = 0
            for i, premise in enumerate(parsed_premises):
                self.line_counter += 1
                proof.lines.append(ProofLine(
                    line_number=self.line_counter,
                    formula=premise,
                    justification="Premise",
                    dependencies=[],
                    subproof_level=0
                ))

            # Try to derive conclusion
            available = {self._formula_key(p): i + 1 for i, p in enumerate(parsed_premises)}

            result = self._derive(
                target=parsed_conclusion,
                available=available,
                proof=proof,
                depth=0,
                subproof_level=0
            )

            if result:
                proof.is_valid = True
            else:
                proof.is_valid = False
                proof.error_message = "Could not find a valid proof"

            return proof

        except Exception as e:
            return Proof(
                premises=[],
                conclusion=Atom("ERROR"),
                lines=[],
                is_valid=False,
                error_message=str(e)
            )

    def _formula_key(self, formula: ASTNode) -> str:
        """Get a unique key for a formula."""
        return formula.to_string()

    def _formulas_equal(self, f1: ASTNode, f2: ASTNode) -> bool:
        """Check if two formulas are structurally equal."""
        return self._formula_key(f1) == self._formula_key(f2)

    def _derive(
        self,
        target: ASTNode,
        available: dict[str, int],
        proof: Proof,
        depth: int,
        subproof_level: int
    ) -> Optional[int]:
        """
        Try to derive a target formula.

        Returns line number if successful, None otherwise.
        """
        if depth > self.max_depth:
            return None

        target_key = self._formula_key(target)

        # Check if already available
        if target_key in available:
            return available[target_key]

        # EARLY CHECK: Direct commutation (avoid expensive subproof exploration)
        if isinstance(target, BinaryOp) and target.operator in ["and", "or"]:
            commuted = BinaryOp(target.operator, target.right, target.left)
            commuted_key = self._formula_key(commuted)
            if commuted_key in available:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"Comm {available[commuted_key]}",
                    dependencies=[available[commuted_key]],
                    subproof_level=subproof_level
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # Try different strategies based on the target's structure

        # 1. Conjunction Introduction (∧I)
        if isinstance(target, BinaryOp) and target.operator == "and":
            left_line = self._derive(target.left, available, proof, depth + 1, subproof_level)
            if left_line:
                right_line = self._derive(target.right, available, proof, depth + 1, subproof_level)
                if right_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"∧I {left_line}, {right_line}",
                        dependencies=[left_line, right_line],
                        subproof_level=subproof_level
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # 2. Disjunction Introduction (∨I)
        if isinstance(target, BinaryOp) and target.operator == "or":
            # Try to derive left disjunct
            left_line = self._derive(target.left, available, proof, depth + 1, subproof_level)
            if left_line:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"∨I {left_line}",
                    dependencies=[left_line],
                    subproof_level=subproof_level
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

            # Try to derive right disjunct
            right_line = self._derive(target.right, available, proof, depth + 1, subproof_level)
            if right_line:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"∨I {right_line}",
                    dependencies=[right_line],
                    subproof_level=subproof_level
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 3. Conditional Introduction (→I) - Subproof
        if isinstance(target, BinaryOp) and target.operator == "implies":
            # Start subproof by assuming antecedent
            self.line_counter += 1
            assumption_line = self.line_counter
            assumption = ProofLine(
                line_number=self.line_counter,
                formula=target.left,
                justification="Assumption",
                dependencies=[],
                subproof_level=subproof_level + 1,
                assumption=True
            )
            proof.lines.append(assumption)

            # Add assumption to available formulas
            sub_available = available.copy()
            sub_available[self._formula_key(target.left)] = assumption_line

            # Try to derive consequent
            consequent_line = self._derive(
                target.right,
                sub_available,
                proof,
                depth + 1,
                subproof_level + 1
            )

            if consequent_line:
                # Close subproof with →I
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"→I {assumption_line}-{consequent_line}",
                    dependencies=[assumption_line, consequent_line],
                    subproof_level=subproof_level
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 4. Double Negation Elimination (DN)
        if isinstance(target, ASTNode):
            # Look for ¬¬target in available
            double_neg = Negation(Negation(target))
            double_neg_key = self._formula_key(double_neg)
            if double_neg_key in available:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"DN {available[double_neg_key]}",
                    dependencies=[available[double_neg_key]],
                    subproof_level=subproof_level
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 5. Modus Ponens (→E)
        for key, line_num in list(available.items()):
            formula = self._find_formula_by_line(proof, line_num)
            if formula and isinstance(formula, BinaryOp) and formula.operator == "implies":
                if self._formulas_equal(formula.right, target):
                    # Found φ → target, need to derive φ
                    antecedent_line = self._derive(
                        formula.left,
                        available,
                        proof,
                        depth + 1,
                        subproof_level
                    )
                    if antecedent_line:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"→E {line_num}, {antecedent_line}",
                            dependencies=[line_num, antecedent_line],
                            subproof_level=subproof_level
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

        # 6. Conjunction Elimination (∧E)
        for key, line_num in list(available.items()):
            formula = self._find_formula_by_line(proof, line_num)
            if formula and isinstance(formula, BinaryOp) and formula.operator == "and":
                if self._formulas_equal(formula.left, target):
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"∧E {line_num}",
                        dependencies=[line_num],
                        subproof_level=subproof_level
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter
                if self._formulas_equal(formula.right, target):
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"∧E {line_num}",
                        dependencies=[line_num],
                        subproof_level=subproof_level
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # 7. Modus Tollens (MT)
        if isinstance(target, Negation):
            inner = target.operand
            for key, line_num in list(available.items()):
                formula = self._find_formula_by_line(proof, line_num)
                if formula and isinstance(formula, BinaryOp) and formula.operator == "implies":
                    if self._formulas_equal(formula.left, inner):
                        # Found inner → ψ, need ¬ψ
                        neg_consequent = Negation(formula.right)
                        neg_line = self._derive(
                            neg_consequent,
                            available,
                            proof,
                            depth + 1,
                            subproof_level
                        )
                        if neg_line:
                            self.line_counter += 1
                            line = ProofLine(
                                line_number=self.line_counter,
                                formula=target,
                                justification=f"MT {line_num}, {neg_line}",
                                dependencies=[line_num, neg_line],
                                subproof_level=subproof_level
                            )
                            proof.lines.append(line)
                            available[target_key] = self.line_counter
                            return self.line_counter

        # 8. Disjunctive Syllogism (DS)
        for key, line_num in list(available.items()):
            formula = self._find_formula_by_line(proof, line_num)
            if formula and isinstance(formula, BinaryOp) and formula.operator == "or":
                # φ ∨ ψ, ¬φ ⊢ ψ
                if self._formulas_equal(formula.right, target):
                    neg_left = Negation(formula.left)
                    neg_line = self._derive(neg_left, available, proof, depth + 1, subproof_level)
                    if neg_line:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"DS {line_num}, {neg_line}",
                            dependencies=[line_num, neg_line],
                            subproof_level=subproof_level
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

                # φ ∨ ψ, ¬ψ ⊢ φ
                if self._formulas_equal(formula.left, target):
                    neg_right = Negation(formula.right)
                    neg_line = self._derive(neg_right, available, proof, depth + 1, subproof_level)
                    if neg_line:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"DS {line_num}, {neg_line}",
                            dependencies=[line_num, neg_line],
                            subproof_level=subproof_level
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

        # 9. Biconditional Elimination (↔E)
        for key, line_num in list(available.items()):
            formula = self._find_formula_by_line(proof, line_num)
            if formula and isinstance(formula, BinaryOp) and formula.operator == "iff":
                # φ ↔ ψ, φ ⊢ ψ
                if self._formulas_equal(formula.right, target):
                    left_line = self._derive(formula.left, available, proof, depth + 1, subproof_level)
                    if left_line:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"↔E {line_num}, {left_line}",
                            dependencies=[line_num, left_line],
                            subproof_level=subproof_level
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

                # φ ↔ ψ, ψ ⊢ φ
                if self._formulas_equal(formula.left, target):
                    right_line = self._derive(formula.right, available, proof, depth + 1, subproof_level)
                    if right_line:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"↔E {line_num}, {right_line}",
                            dependencies=[line_num, right_line],
                            subproof_level=subproof_level
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

        # 10. Hypothetical Syllogism (HS): φ → ψ, ψ → χ ⊢ φ → χ
        if isinstance(target, BinaryOp) and target.operator == "implies":
            for key1, line1 in list(available.items()):
                f1 = self._find_formula_by_line(proof, line1)
                if f1 and isinstance(f1, BinaryOp) and f1.operator == "implies":
                    if self._formulas_equal(f1.left, target.left):
                        # Found φ → ψ, now look for ψ → χ
                        for key2, line2 in list(available.items()):
                            f2 = self._find_formula_by_line(proof, line2)
                            if f2 and isinstance(f2, BinaryOp) and f2.operator == "implies":
                                if self._formulas_equal(f2.left, f1.right) and \
                                   self._formulas_equal(f2.right, target.right):
                                    self.line_counter += 1
                                    line = ProofLine(
                                        line_number=self.line_counter,
                                        formula=target,
                                        justification=f"HS {line1}, {line2}",
                                        dependencies=[line1, line2],
                                        subproof_level=subproof_level
                                    )
                                    proof.lines.append(line)
                                    available[target_key] = self.line_counter
                                    return self.line_counter

        # 11. Negation Introduction (¬I) via Reductio - [φ ⊢ ⊥] ⊢ ¬φ
        if isinstance(target, Negation):
            inner = target.operand
            # Start subproof assuming the un-negated formula
            self.line_counter += 1
            assumption_line = self.line_counter
            assumption = ProofLine(
                line_number=self.line_counter,
                formula=inner,
                justification="Assumption (for ¬I)",
                dependencies=[],
                subproof_level=subproof_level + 1,
                assumption=True
            )
            proof.lines.append(assumption)

            sub_available = available.copy()
            sub_available[self._formula_key(inner)] = assumption_line

            # Try to derive contradiction
            contradiction = TruthValue(False)  # ⊥
            contra_line = self._derive(
                contradiction,
                sub_available,
                proof,
                depth + 1,
                subproof_level + 1
            )

            if contra_line:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"¬I {assumption_line}-{contra_line}",
                    dependencies=[assumption_line, contra_line],
                    subproof_level=subproof_level
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 12. Negation Elimination (¬E): φ, ¬φ ⊢ ⊥
        if isinstance(target, TruthValue) and not target.value:
            for key, line_num in list(available.items()):
                formula = self._find_formula_by_line(proof, line_num)
                if formula:
                    # Look for ¬formula
                    neg_formula = Negation(formula)
                    neg_key = self._formula_key(neg_formula)
                    if neg_key in available:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"¬E {line_num}, {available[neg_key]}",
                            dependencies=[line_num, available[neg_key]],
                            subproof_level=subproof_level
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

                    # Also check the other direction: ¬φ and φ
                    if isinstance(formula, Negation):
                        inner_key = self._formula_key(formula.operand)
                        if inner_key in available:
                            self.line_counter += 1
                            line = ProofLine(
                                line_number=self.line_counter,
                                formula=target,
                                justification=f"¬E {available[inner_key]}, {line_num}",
                                dependencies=[available[inner_key], line_num],
                                subproof_level=subproof_level
                            )
                            proof.lines.append(line)
                            available[target_key] = self.line_counter
                            return self.line_counter

        # 13. Ex Falso Quodlibet (⊥E): ⊥ ⊢ φ
        contradiction = TruthValue(False)
        contra_key = self._formula_key(contradiction)
        if contra_key in available:
            self.line_counter += 1
            line = ProofLine(
                line_number=self.line_counter,
                formula=target,
                justification=f"⊥E {available[contra_key]}",
                dependencies=[available[contra_key]],
                subproof_level=subproof_level
            )
            proof.lines.append(line)
            available[target_key] = self.line_counter
            return self.line_counter

        # 14. Biconditional Introduction (↔I) - requires two subproofs
        if isinstance(target, BinaryOp) and target.operator == "iff":
            # First subproof: assume left, derive right
            self.line_counter += 1
            assume1_line = self.line_counter
            assume1 = ProofLine(
                line_number=self.line_counter,
                formula=target.left,
                justification="Assumption (for ↔I)",
                dependencies=[],
                subproof_level=subproof_level + 1,
                assumption=True
            )
            proof.lines.append(assume1)

            sub1_available = available.copy()
            sub1_available[self._formula_key(target.left)] = assume1_line

            right_line = self._derive(
                target.right,
                sub1_available,
                proof,
                depth + 1,
                subproof_level + 1
            )

            if right_line:
                # Second subproof: assume right, derive left
                self.line_counter += 1
                assume2_line = self.line_counter
                assume2 = ProofLine(
                    line_number=self.line_counter,
                    formula=target.right,
                    justification="Assumption (for ↔I)",
                    dependencies=[],
                    subproof_level=subproof_level + 1,
                    assumption=True
                )
                proof.lines.append(assume2)

                sub2_available = available.copy()
                sub2_available[self._formula_key(target.right)] = assume2_line

                left_line = self._derive(
                    target.left,
                    sub2_available,
                    proof,
                    depth + 1,
                    subproof_level + 1
                )

                if left_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"↔I {assume1_line}-{right_line}, {assume2_line}-{left_line}",
                        dependencies=[assume1_line, right_line, assume2_line, left_line],
                        subproof_level=subproof_level
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # 15. Constructive Dilemma: (φ → ψ), (χ → ω), (φ ∨ χ) ⊢ (ψ ∨ ω)
        if isinstance(target, BinaryOp) and target.operator == "or":
            for key1, line1 in list(available.items()):
                f1 = self._find_formula_by_line(proof, line1)
                if f1 and isinstance(f1, BinaryOp) and f1.operator == "implies":
                    if self._formulas_equal(f1.right, target.left):
                        # Found φ → ψ where ψ is left disjunct
                        for key2, line2 in list(available.items()):
                            f2 = self._find_formula_by_line(proof, line2)
                            if f2 and isinstance(f2, BinaryOp) and f2.operator == "implies":
                                if self._formulas_equal(f2.right, target.right):
                                    # Found χ → ω where ω is right disjunct
                                    # Now look for φ ∨ χ
                                    disjunction = BinaryOp("or", f1.left, f2.left)
                                    disj_line = self._derive(
                                        disjunction,
                                        available,
                                        proof,
                                        depth + 1,
                                        subproof_level
                                    )
                                    if disj_line:
                                        self.line_counter += 1
                                        line = ProofLine(
                                            line_number=self.line_counter,
                                            formula=target,
                                            justification=f"CD {line1}, {line2}, {disj_line}",
                                            dependencies=[line1, line2, disj_line],
                                            subproof_level=subproof_level
                                        )
                                        proof.lines.append(line)
                                        available[target_key] = self.line_counter
                                        return self.line_counter

        # 16. Disjunction Elimination (∨E): φ ∨ ψ, [φ ⊢ χ], [ψ ⊢ χ] ⊢ χ
        # Look for available disjunctions
        for key, line_num in list(available.items()):
            formula = self._find_formula_by_line(proof, line_num)
            if formula and isinstance(formula, BinaryOp) and formula.operator == "or":
                # Found φ ∨ ψ, now try two subproofs
                # Subproof 1: assume φ, derive target
                self.line_counter += 1
                assume1_line = self.line_counter
                assume1 = ProofLine(
                    line_number=self.line_counter,
                    formula=formula.left,
                    justification="Assumption (for ∨E)",
                    dependencies=[],
                    subproof_level=subproof_level + 1,
                    assumption=True
                )
                proof.lines.append(assume1)

                sub1_available = available.copy()
                sub1_available[self._formula_key(formula.left)] = assume1_line

                target_from_left = self._derive(
                    target,
                    sub1_available,
                    proof,
                    depth + 1,
                    subproof_level + 1
                )

                if target_from_left:
                    # Subproof 2: assume ψ, derive target
                    self.line_counter += 1
                    assume2_line = self.line_counter
                    assume2 = ProofLine(
                        line_number=self.line_counter,
                        formula=formula.right,
                        justification="Assumption (for ∨E)",
                        dependencies=[],
                        subproof_level=subproof_level + 1,
                        assumption=True
                    )
                    proof.lines.append(assume2)

                    sub2_available = available.copy()
                    sub2_available[self._formula_key(formula.right)] = assume2_line

                    target_from_right = self._derive(
                        target,
                        sub2_available,
                        proof,
                        depth + 1,
                        subproof_level + 1
                    )

                    if target_from_right:
                        self.line_counter += 1
                        line = ProofLine(
                            line_number=self.line_counter,
                            formula=target,
                            justification=f"∨E {line_num}, {assume1_line}-{target_from_left}, {assume2_line}-{target_from_right}",
                            dependencies=[line_num, assume1_line, target_from_left, assume2_line, target_from_right],
                            subproof_level=subproof_level
                        )
                        proof.lines.append(line)
                        available[target_key] = self.line_counter
                        return self.line_counter

        # 17. Reiteration (R): φ ⊢ φ - Already handled by checking available

        # 18. Double Negation Introduction (DNI): φ ⊢ ¬¬φ
        if isinstance(target, Negation) and isinstance(target.operand, Negation):
            inner = target.operand.operand
            inner_line = self._derive(inner, available, proof, depth + 1, subproof_level)
            if inner_line:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"DNI {inner_line}",
                    dependencies=[inner_line],
                    subproof_level=subproof_level
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 19. DeMorgan's Laws
        # ¬(φ ∧ ψ) from (¬φ ∨ ¬ψ)
        if isinstance(target, Negation) and isinstance(target.operand, BinaryOp):
            inner_op = target.operand
            if inner_op.operator == "and":
                # Looking for ¬φ ∨ ¬ψ to derive ¬(φ ∧ ψ)
                demorgan_equiv = BinaryOp("or", Negation(inner_op.left), Negation(inner_op.right))
                demorgan_line = self._derive(demorgan_equiv, available, proof, depth + 1, subproof_level)
                if demorgan_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"DeM {demorgan_line}",
                        dependencies=[demorgan_line],
                        subproof_level=subproof_level
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

            if inner_op.operator == "or":
                # Looking for ¬φ ∧ ¬ψ to derive ¬(φ ∨ ψ)
                demorgan_equiv = BinaryOp("and", Negation(inner_op.left), Negation(inner_op.right))
                demorgan_line = self._derive(demorgan_equiv, available, proof, depth + 1, subproof_level)
                if demorgan_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"DeM {demorgan_line}",
                        dependencies=[demorgan_line],
                        subproof_level=subproof_level
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # DeMorgan's: (¬φ ∨ ¬ψ) from ¬(φ ∧ ψ)
        if isinstance(target, BinaryOp) and target.operator == "or":
            if isinstance(target.left, Negation) and isinstance(target.right, Negation):
                # Looking for ¬(φ ∧ ψ) to derive ¬φ ∨ ¬ψ
                conjunction = BinaryOp("and", target.left.operand, target.right.operand)
                neg_conj = Negation(conjunction)
                neg_conj_line = self._derive(neg_conj, available, proof, depth + 1, subproof_level)
                if neg_conj_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"DeM {neg_conj_line}",
                        dependencies=[neg_conj_line],
                        subproof_level=subproof_level
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # DeMorgan's: (¬φ ∧ ¬ψ) from ¬(φ ∨ ψ)
        if isinstance(target, BinaryOp) and target.operator == "and":
            if isinstance(target.left, Negation) and isinstance(target.right, Negation):
                # Looking for ¬(φ ∨ ψ) to derive ¬φ ∧ ¬ψ
                disjunction = BinaryOp("or", target.left.operand, target.right.operand)
                neg_disj = Negation(disjunction)
                neg_disj_line = self._derive(neg_disj, available, proof, depth + 1, subproof_level)
                if neg_disj_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"DeM {neg_disj_line}",
                        dependencies=[neg_disj_line],
                        subproof_level=subproof_level
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # 20. Commutation - (φ ∧ ψ) from (ψ ∧ φ), (φ ∨ ψ) from (ψ ∨ φ)
        if isinstance(target, BinaryOp) and target.operator in ["and", "or"]:
            commuted = BinaryOp(target.operator, target.right, target.left)
            commuted_key = self._formula_key(commuted)
            if commuted_key in available:
                self.line_counter += 1
                rule_name = "Comm" if target.operator == "and" else "Comm"
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"{rule_name} {available[commuted_key]}",
                    dependencies=[available[commuted_key]],
                    subproof_level=subproof_level
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 21. Material Implication (MI): φ → ψ ⊢ ¬φ ∨ ψ
        if isinstance(target, BinaryOp) and target.operator == "or":
            if isinstance(target.left, Negation):
                # Looking for target.left.operand → target.right
                impl = BinaryOp("implies", target.left.operand, target.right)
                impl_line = self._derive(impl, available, proof, depth + 1, subproof_level)
                if impl_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"MI {impl_line}",
                        dependencies=[impl_line],
                        subproof_level=subproof_level
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # Material Implication reverse: ¬φ ∨ ψ ⊢ φ → ψ
        if isinstance(target, BinaryOp) and target.operator == "implies":
            neg_antecedent = Negation(target.left)
            disj = BinaryOp("or", neg_antecedent, target.right)
            disj_line = self._derive(disj, available, proof, depth + 1, subproof_level)
            if disj_line:
                self.line_counter += 1
                line = ProofLine(
                    line_number=self.line_counter,
                    formula=target,
                    justification=f"MI {disj_line}",
                    dependencies=[disj_line],
                    subproof_level=subproof_level
                )
                proof.lines.append(line)
                available[target_key] = self.line_counter
                return self.line_counter

        # 22. Transposition (Trans): φ → ψ ⊢ ¬ψ → ¬φ
        if isinstance(target, BinaryOp) and target.operator == "implies":
            if isinstance(target.left, Negation) and isinstance(target.right, Negation):
                # Looking for target.right.operand → target.left.operand
                original = BinaryOp("implies", target.right.operand, target.left.operand)
                original_line = self._derive(original, available, proof, depth + 1, subproof_level)
                if original_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"Trans {original_line}",
                        dependencies=[original_line],
                        subproof_level=subproof_level
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # 23. Exportation (Exp): (φ ∧ ψ) → χ ⊢ φ → (ψ → χ)
        if isinstance(target, BinaryOp) and target.operator == "implies":
            if isinstance(target.right, BinaryOp) and target.right.operator == "implies":
                # Looking for (φ ∧ ψ) → χ
                conj_antecedent = BinaryOp("and", target.left, target.right.left)
                exported = BinaryOp("implies", conj_antecedent, target.right.right)
                exported_line = self._derive(exported, available, proof, depth + 1, subproof_level)
                if exported_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"Exp {exported_line}",
                        dependencies=[exported_line],
                        subproof_level=subproof_level
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # Exportation reverse: φ → (ψ → χ) ⊢ (φ ∧ ψ) → χ
        if isinstance(target, BinaryOp) and target.operator == "implies":
            if isinstance(target.left, BinaryOp) and target.left.operator == "and":
                # Looking for φ → (ψ → χ)
                nested_impl = BinaryOp(
                    "implies",
                    target.left.left,
                    BinaryOp("implies", target.left.right, target.right)
                )
                nested_line = self._derive(nested_impl, available, proof, depth + 1, subproof_level)
                if nested_line:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"Exp {nested_line}",
                        dependencies=[nested_line],
                        subproof_level=subproof_level
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        # 24. Association - regroup conjunctions/disjunctions
        if isinstance(target, BinaryOp) and target.operator in ["and", "or"]:
            # (φ op ψ) op χ from φ op (ψ op χ)
            if isinstance(target.left, BinaryOp) and target.left.operator == target.operator:
                # Target is ((φ op ψ) op χ), look for (φ op (ψ op χ))
                reassoc = BinaryOp(
                    target.operator,
                    target.left.left,
                    BinaryOp(target.operator, target.left.right, target.right)
                )
                reassoc_key = self._formula_key(reassoc)
                if reassoc_key in available:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"Assoc {available[reassoc_key]}",
                        dependencies=[available[reassoc_key]],
                        subproof_level=subproof_level
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

            # φ op (ψ op χ) from (φ op ψ) op χ
            if isinstance(target.right, BinaryOp) and target.right.operator == target.operator:
                # Target is (φ op (ψ op χ)), look for ((φ op ψ) op χ)
                reassoc = BinaryOp(
                    target.operator,
                    BinaryOp(target.operator, target.left, target.right.left),
                    target.right.right
                )
                reassoc_key = self._formula_key(reassoc)
                if reassoc_key in available:
                    self.line_counter += 1
                    line = ProofLine(
                        line_number=self.line_counter,
                        formula=target,
                        justification=f"Assoc {available[reassoc_key]}",
                        dependencies=[available[reassoc_key]],
                        subproof_level=subproof_level
                    )
                    proof.lines.append(line)
                    available[target_key] = self.line_counter
                    return self.line_counter

        return None

    def _find_formula_by_line(self, proof: Proof, line_num: int) -> Optional[ASTNode]:
        """Find formula by line number."""
        for line in proof.lines:
            if line.line_number == line_num:
                return line.formula
        for premise in proof.premises:
            if proof.lines and proof.lines[0].line_number <= line_num <= len(proof.premises):
                idx = line_num - 1
                if 0 <= idx < len(proof.premises):
                    return proof.premises[idx]
        return None

    def generate_truth_table(self, formula: ASTNode) -> dict:
        """Generate a truth table for a formula."""
        atoms = sorted(list(formula.get_atoms()))

        if not atoms:
            # Formula has no atoms (just truth values)
            result = formula.evaluate({})
            return {
                "variables": [],
                "rows": [{"values": {}, "result": result}],
                "is_tautology": result,
                "is_contradiction": not result,
                "is_contingent": False
            }

        rows = []
        all_true = True
        all_false = True

        # Generate all possible truth value assignments
        for values in itertools.product([False, True], repeat=len(atoms)):
            assignment = dict(zip(atoms, values))
            result = formula.evaluate(assignment)
            rows.append({"values": assignment, "result": result})

            if result:
                all_false = False
            else:
                all_true = False

        return {
            "variables": atoms,
            "rows": rows,
            "is_tautology": all_true,
            "is_contradiction": all_false,
            "is_contingent": not all_true and not all_false
        }

    def check_validity(self, premises: list[str], conclusion: str) -> dict:
        """
        Check if an argument is valid using truth tables.
        """
        try:
            parsed_premises = [self.parser.parse(p) for p in premises]
            parsed_conclusion = self.parser.parse(conclusion)

            # Get all atoms
            all_atoms = set()
            for p in parsed_premises:
                all_atoms |= p.get_atoms()
            all_atoms |= parsed_conclusion.get_atoms()
            atoms = sorted(list(all_atoms))

            if not atoms:
                return {"is_valid": True, "counterexample": None}

            # Check all possible assignments
            for values in itertools.product([False, True], repeat=len(atoms)):
                assignment = dict(zip(atoms, values))

                # Check if all premises are true
                all_premises_true = all(p.evaluate(assignment) for p in parsed_premises)

                # If premises true but conclusion false, invalid
                if all_premises_true and not parsed_conclusion.evaluate(assignment):
                    return {
                        "is_valid": False,
                        "counterexample": assignment
                    }

            return {"is_valid": True, "counterexample": None}

        except Exception as e:
            return {"is_valid": False, "error": str(e)}


# Main interface
class ProofChecker:
    """Main interface for proof checking and solving."""

    def __init__(self):
        self.solver = ProofSolver()
        self.parser = TFLParser()

    def solve_proof(
        self,
        premises: list[str],
        conclusion: str,
        logic_type: str = "TFL"
    ) -> dict:
        """Solve a proof and return step-by-step solution."""
        proof = self.solver.solve(premises, conclusion, logic_type)
        return proof.to_dict()

    def check_validity(self, premises: list[str], conclusion: str) -> dict:
        """Check if an argument is valid."""
        return self.solver.check_validity(premises, conclusion)

    def generate_truth_table(self, formula: str) -> dict:
        """Generate a truth table for a formula."""
        parsed = self.parser.parse(formula)
        return self.solver.generate_truth_table(parsed)

    def parse_formula(self, formula: str) -> dict:
        """Parse a formula and return its structure."""
        try:
            parsed = self.parser.parse(formula)
            return {
                "success": True,
                "formula": parsed.to_string(),
                "ast": parsed.to_dict(),
                "atoms": list(parsed.get_atoms())
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
